// collision_search.cpp
//
// Purpose:
//   Implement the loop of the MAPF-LNS2 repair for trains: pick a group, replan it with few
//   clashes, keep the result when it clashes no more than before. The group rules are
//   in collision_groups.cpp.
//
// Inputs:
//   A first plan that may clash.
//
// Outputs:
//   A plan and its number of clashing pairs.
//
// Example:
//   bool valid = search.run(late_timetable, 8, 10.0);

#include "rail_recovery/recovery/collision_search.hpp"

#include <algorithm>
#include <chrono>
#include <utility>

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

// One clash costs more than any detour, so the search minimizes clashes first and travel
// time second, as the paper's SIPPS does.
constexpr Cost kClashCost = kCostUnit * 100000LL;
constexpr double kReactionFactor = 0.1;  // the paper's gamma

}  // namespace

CollisionSearch::CollisionSearch(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                                 const std::vector<int>* walls, int current_time, int horizon,
                                 Random& random)
    : graph_(graph),
      trains_(trains),
      random_(random),
      table_(graph, current_time, kClashCost, /*stay_at_target=*/false),
      occupancy_(graph.num_cells(), current_time),
      search_(graph, table_, horizon),
      paths_(trains.size()),
      clashes_(trains.size()) {
  search_.use_walls(walls);
}

void CollisionSearch::put(int train, Path path) {
  const std::size_t i = static_cast<std::size_t>(train);
  for (const int other : occupancy_.clashes(path, train)) {
    clashes_[i].insert(other);
    clashes_[static_cast<std::size_t>(other)].insert(train);
    ++pairs_;
  }
  table_.insert(path);
  occupancy_.insert(train, path);
  paths_[i] = std::move(path);
}

void CollisionSearch::take_out(int train) {
  const std::size_t i = static_cast<std::size_t>(train);
  for (const int other : clashes_[i]) {
    clashes_[static_cast<std::size_t>(other)].erase(train);
    --pairs_;
  }
  clashes_[i].clear();
  table_.erase(paths_[i]);
  occupancy_.erase(train, paths_[i]);
  paths_[i] = Path{};
}

bool CollisionSearch::run(std::vector<Path> first_plan, int group_size, double max_seconds,
                          int patience) {
  const Clock::time_point start = Clock::now();
  const auto out_of_time = [&] {
    return std::chrono::duration<double>(Clock::now() - start).count() >= max_seconds;
  };
  for (std::size_t i = 0; i < first_plan.size(); ++i) {
    put(static_cast<int>(i), std::move(first_plan[i]));
  }
  pairs_at_start_ = pairs_;
  std::vector<Path> saved;
  int stalled = 0;
  while (pairs_ > 0 && stalled < patience && !out_of_time()) {
    ++rounds_;
    const Rule rule = choose_rule();
    std::vector<int> group = pick_group(rule, group_size);
    random_.shuffle(group);
    const int before = pairs_;
    saved.clear();
    for (const int i : group) {
      saved.push_back(paths_[static_cast<std::size_t>(i)]);
      take_out(i);
    }
    // More pairs only ever get added, so the round is lost once there are too many.
    std::size_t done = 0;
    for (; done < group.size() && pairs_ <= before && !out_of_time(); ++done) {
      Path path = search_.find(trains_[static_cast<std::size_t>(group[done])]);
      ++searches_;
      if (path.empty()) break;
      put(group[done], std::move(path));
    }
    const bool keep = done == group.size() && pairs_ <= before;
    if (!keep) {
      for (std::size_t g = 0; g < done; ++g) take_out(group[g]);
      for (std::size_t g = 0; g < group.size(); ++g) put(group[g], std::move(saved[g]));
    }
    stalled = pairs_ < before ? 0 : stalled + 1;
    double& weight = weights_[static_cast<std::size_t>(rule)];
    weight = kReactionFactor * std::max(0, before - pairs_) + (1.0 - kReactionFactor) * weight;
  }
  return pairs_ == 0;
}

}  // namespace rail_recovery
