// resource_pricing.cpp
//
// Purpose:
//   Implement Algorithm 1 of adaptive resource pricing: the first plan, the
//   price-and-replan rounds, stagnation and perturbation.
//
// Inputs:
//   Trains, a PricingRequest and optionally the first paths.
//
// Outputs:
//   A feasible plan, or the last clashing one when a limit was reached first.
//
// Example:
//   bool feasible = pricing.run({});

#include "rail_recovery/pricing/resource_pricing.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <set>
#include <utility>

namespace rail_recovery {
namespace {

Cost to_cost(double value) {
  return static_cast<Cost>(std::llround(value * static_cast<double>(kCostUnit)));
}

int cell_at(const Path& path, int time) {
  const int state = path.state_at(time);
  return state < 0 ? -1 : state_cell(state);
}

}  // namespace

ResourcePricing::ResourcePricing(const RailGraph& graph, std::vector<PricedTrain> trains,
                                 int first_time, int horizon, bool stay_at_target,
                                 const PricingRequest& request, Random& random)
    : trains_(std::move(trains)),
      stay_at_target_(stay_at_target),
      request_(request),
      random_(random),
      table_(graph, first_time, to_cost(request.base_price), stay_at_target),
      search_(graph, table_, horizon),
      interval_search_(graph, table_, horizon),
      hard_targets_(graph, trains_, request.hard_target_threshold, stay_at_target),
      paths_(trains_.size()),
      increment_(to_cost(request.price_increment)),
      clock_start_(Clock::now()) {
  for (std::size_t i = 0; i < trains_.size(); ++i) trains_[i].index = static_cast<int>(i);
  if (request.section_prices) {
    sections_ = std::make_unique<SectionPrices>(graph, trains_, to_cost(request.section_base_price),
                                                request.hard_section_threshold);
    search_.use_sections(sections_.get());
    interval_search_.use_sections(sections_.get());
  }
}

double ResourcePricing::elapsed() const {
  return std::chrono::duration<double>(Clock::now() - clock_start_).count();
}

bool ResourcePricing::out_of_time() const {
  return elapsed() >= request_.max_seconds - request_.repair_seconds;
}

bool ResourcePricing::make_first_plan(std::vector<Path> first_paths) {
  for (std::size_t i = 0; i < trains_.size(); ++i) {
    if (first_paths.empty()) {
      if (out_of_time()) return false;
      paths_[i] = find_path(trains_[i]);
      ++searches_;
      if (paths_[i].empty()) return false;
    } else {
      paths_[i] = std::move(first_paths[i]);
    }
    table_.insert(paths_[i]);
    if (sections_) sections_->insert(static_cast<int>(i), paths_[i]);
    hard_targets_.path_set(static_cast<int>(i), paths_[i].arrival_time());
  }
  return true;
}

Path ResourcePricing::find_path(const PricedTrain& train, const std::vector<Cost>* heuristic) {
  return request_.search == SearchKind::kInterval ? interval_search_.find(train, heuristic)
                                                  : search_.find(train, heuristic);
}

std::vector<int> ResourcePricing::users_of(const Resource& resource) const {
  std::vector<int> users;
  const int owner = resource.type == ResourceType::kTarget ? hard_targets_.owner(resource.id) : -1;
  const int held_from = owner >= 0 ? table_.target_time(resource.id) : 0;
  for (std::size_t i = 0; i < paths_.size(); ++i) {
    const Path& path = paths_[i];
    if (path.empty()) continue;
    bool uses = false;
    if (resource.type == ResourceType::kVertex) {
      uses = cell_at(path, resource.time) == resource.id;
    } else if (resource.type == ResourceType::kEdge) {
      const int from = cell_at(path, resource.time - 1);
      const int to = cell_at(path, resource.time);
      uses = from >= 0 && to >= 0 && table_.edge_id(from, to) == resource.id;
    } else if (static_cast<int>(i) == owner) {
      uses = true;
    } else {
      for (int time = std::max(held_from + 1, path.start_time);
           !uses && time <= path.arrival_time(); ++time) {
        uses = cell_at(path, time) == resource.id;
      }
    }
    if (uses) users.push_back(static_cast<int>(i));
  }
  return users;
}

void ResourcePricing::remove(const std::vector<int>& trains) {
  for (const int i : trains) {
    Path& path = paths_[static_cast<std::size_t>(i)];
    if (path.empty()) continue;
    table_.erase(path);
    if (sections_) sections_->erase(i);
    hard_targets_.path_removed(i);
    path = Path{};
  }
}

bool ResourcePricing::replan(std::vector<int> trains, const Resource* cause) {
  random_.shuffle(trains);
  const bool hard = cause != nullptr && cause->type == ResourceType::kTarget &&
                    request_.beam_width > 0 && hard_targets_.is_hard(cause->id);
  for (const int i : trains) {
    const PricedTrain& train = trains_[static_cast<std::size_t>(i)];
    Path path;
    if (!hard) {
      path = find_path(train);
    } else if (hard_targets_.owner(cause->id) == i) {
      path = search_.find_beam(train, request_.beam_width);
    } else {
      path = find_path(train, &hard_targets_.heuristic(i, cause->id, table_));
    }
    ++searches_;
    if (path.empty()) return false;
    table_.insert(path);
    if (sections_) sections_->insert(i, path);
    hard_targets_.path_set(i, path.arrival_time());
    paths_[static_cast<std::size_t>(i)] = std::move(path);
  }
  return true;
}

void ResourcePricing::raise_price(const Resource& resource, const std::vector<int>& users) {
  table_.raise(resource, increment_);
  if (resource.type == ResourceType::kTarget) {
    hard_targets_.after_raise(resource.id, users, table_);
  }
}

bool ResourcePricing::raise_section(const Resource& resource, const std::vector<int>& users) {
  for (std::size_t x = 0; x < users.size(); ++x) {
    for (std::size_t y = x + 1; y < users.size(); ++y) {
      const int section = sections_->meeting_section(users[x], users[y], resource.time);
      if (section < 0) continue;
      sections_->raise(section, users[x], users[y], increment_);
      return true;
    }
  }
  return false;
}

std::vector<std::vector<int>> ResourcePricing::clashing_groups() const {
  std::vector<std::vector<int>> groups;
  for (std::size_t k = 0; k < table_.num_overloaded(); ++k) {
    groups.push_back(users_of(table_.overloaded(k)));
  }
  return groups;
}

bool ResourcePricing::complete() const {
  return std::none_of(paths_.begin(), paths_.end(), [](const Path& path) { return path.empty(); });
}

bool ResourcePricing::perturb() {
  ++perturbations_;
  table_.scale(request_.perturbation_scale);
  if (sections_) sections_->scale(request_.perturbation_scale);
  increment_ = std::min(kMaxPrice, static_cast<Cost>(std::llround(
                                       static_cast<double>(increment_) *
                                       request_.perturbation_scale)));
  std::set<int> clashing;
  for (const std::vector<int>& users : clashing_groups()) {
    clashing.insert(users.begin(), users.end());
  }
  std::vector<int> chosen(clashing.begin(), clashing.end());
  random_.shuffle(chosen);
  const double share = std::ceil(static_cast<double>(chosen.size()) * request_.replan_share);
  chosen.resize(std::min(chosen.size(), static_cast<std::size_t>(std::max(1.0, share))));
  remove(chosen);
  return replan(std::move(chosen), nullptr);
}

void ResourcePricing::check_stagnation() {
  const int overload = static_cast<int>(table_.num_overloaded());
  if (request_.stagnation_rounds <= 0 || overload == 0) return;
  if (overload < best_overload_) {
    best_overload_ = overload;
    stalled_rounds_ = 0;
    return;
  }
  ++stalled_rounds_;
  if (stalled_rounds_ < request_.stagnation_rounds) return;
  if (request_.stagnation_rule == StagnationRule::kPaper) {
    if (!perturb()) failed_ = true;
    best_overload_ = static_cast<int>(table_.num_overloaded());
    stalled_rounds_ = 0;
    return;
  }
  // The authors' program waits until the overload has clearly grown, or three times as long,
  // and measures progress from the overload before the perturbation.
  const double grown = best_overload_ + std::max(10.0, best_overload_ * 0.2);
  if (overload >= grown || stalled_rounds_ >= 3 * request_.stagnation_rounds) {
    if (!perturb()) failed_ = true;
    best_overload_ = overload;
    stalled_rounds_ = 0;
  }
}

bool ResourcePricing::run(std::vector<Path> first_paths) {
  return start(std::move(first_paths)) && improve(std::numeric_limits<double>::infinity());
}

bool ResourcePricing::start(std::vector<Path> first_paths) {
  if (!make_first_plan(std::move(first_paths))) return false;
  start_seconds_ = elapsed();
  overloads_at_start_ = static_cast<int>(table_.num_overloaded());
  best_overload_ = overloads_at_start_;
  return true;
}

bool ResourcePricing::improve(double until_seconds) {
  while (table_.num_overloaded() > 0) {
    if (failed_ || out_of_time() || elapsed() >= until_seconds) return false;
    if (request_.max_rounds >= 0 && rounds_ >= request_.max_rounds) return false;
    const Resource resource = table_.overloaded(
        static_cast<std::size_t>(random_.below(table_.num_overloaded())));
    const std::vector<int> users = users_of(resource);
    // The section is looked up while its users are still on it.
    const bool section_raised = sections_ && raise_section(resource, users);
    remove(users);
    if (!section_raised) raise_price(resource, users);
    if (!replan(users, &resource)) return false;
    ++rounds_;
    check_stagnation();
  }
  return true;
}

}  // namespace rail_recovery
