// push_repair.cpp
//
// Purpose:
//   Implement PushPlan with its backtracking and the anytime loop around it.
//
// Inputs:
//   A clash-free plan.
//
// Outputs:
//   A clash-free plan that is no later in total.
//
// Example:
//   repair.run(random, 5.0);

#include "rail_recovery/recovery/push_repair.hpp"

#include <algorithm>
#include <limits>
#include <numeric>

namespace rail_recovery {

PushRepair::PushRepair(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                       const std::vector<int>* walls, int current_time, int horizon,
                       std::vector<Path> plan, std::vector<int> aims, const PushSettings& settings)
    : trains_(trains),
      settings_(settings),
      search_(graph, walls, current_time, horizon),
      plan_(std::move(plan)),
      aims_(std::move(aims)),
      protected_(plan_.size(), 0),
      visits_(plan_.size(), 0) {
  for (std::size_t i = 0; i < plan_.size(); ++i) search_.put(static_cast<int>(i), plan_[i]);
}

PushBan PushRepair::ban_for(const PushRoute& route) const {
  if (settings_.ban == PushBanKind::kTrain) return {route.met};
  if (settings_.ban == PushBanKind::kStep || route.clash_cell < 0) {
    return {route.met, -1, route.clash_time, route.clash_time};
  }
  int first = route.clash_time;
  int last = route.clash_time;
  while (search_.on(route.clash_cell, first - 1) == route.met) --first;
  while (search_.on(route.clash_cell, last + 1) == route.met) ++last;
  return {route.met, route.clash_cell, first, last};
}

bool PushRepair::push_plan(int train, bool first, long long& slack, Clock::time_point until) {
  const std::size_t i = static_cast<std::size_t>(train);
  if (visits_[i] >= settings_.visits) return false;
  ++visits_[i];
  const long long old_arrival = plan_[i].arrival_time();
  std::vector<PushBan> bans;
  while (Clock::now() < until) {
    ++searches_;
    // The first train must gain a step; the others may lose what has been gained so far.
    const long long limit = old_arrival + slack + (first ? 0 : 1);
    PushRoute route =
        search_.find(trains_[i], protected_, bans,
                     settings_.bounded ? static_cast<int>(limit) : std::numeric_limits<int>::max());
    if (route.path.empty()) return false;
    long long left = slack + old_arrival - route.path.arrival_time();
    bool done = route.met < 0;
    if (!done) {
      ++pushes_;
      bans.push_back(ban_for(route));
      const Path& other = plan_[static_cast<std::size_t>(route.met)];
      search_.take_out(other);
      search_.put(train, route.path);
      protected_[i] += 2;
      done = push_plan(route.met, false, left, until);
      protected_[i] -= 2;
      if (!done) {
        search_.take_out(route.path);
        search_.put(route.met, other);
      }
    } else {
      search_.put(train, route.path);
    }
    if (done) {
      slack = left;
      undo_.emplace_back(train, std::move(plan_[i]));
      plan_[i] = std::move(route.path);
      return true;
    }
  }
  return false;
}

void PushRepair::call(int train, Clock::time_point until) {
  ++calls_;
  undo_.clear();
  std::fill(visits_.begin(), visits_.end(), 0);
  long long slack = 0;
  search_.take_out(plan_[static_cast<std::size_t>(train)]);
  if (!push_plan(train, true, slack, until)) {
    search_.put(train, plan_[static_cast<std::size_t>(train)]);
  } else if (slack < 0) {  // later in total: back to the old plans
    for (const auto& [i, path] : undo_) search_.take_out(plan_[static_cast<std::size_t>(i)]);
    for (auto& [i, path] : undo_) {
      search_.put(i, path);
      plan_[static_cast<std::size_t>(i)] = std::move(path);
    }
  } else if (slack > 0) {
    ++kept_;
  }
}

int PushRepair::draw(Random& random) const {
  if (!settings_.draw_late) return static_cast<int>(random.below(plan_.size()));
  std::uint64_t total = 0;
  for (std::size_t i = 0; i < plan_.size(); ++i) total += static_cast<std::uint64_t>(lateness(i));
  if (total == 0) return -1;
  std::uint64_t ticket = random.below(total);
  for (std::size_t i = 0; i < plan_.size(); ++i) {
    const std::uint64_t share = static_cast<std::uint64_t>(lateness(i));
    if (ticket < share) return static_cast<int>(i);
    ticket -= share;
  }
  return -1;
}

void PushRepair::run(Random& random, double max_seconds) {
  const auto after = [](double seconds) {
    return std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(seconds));
  };
  const Clock::time_point end = Clock::now() + after(max_seconds);
  const auto until = [&] { return std::min(end, Clock::now() + after(settings_.call_seconds)); };
  if (settings_.first_pass) {
    // The planning queue of the paper: the latest train has the highest priority, and trains
    // with a higher priority must not be pushed.
    std::vector<int> late(plan_.size());
    for (std::size_t i = 0; i < plan_.size(); ++i) late[i] = lateness(i);
    std::vector<int> order(plan_.size());
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) {
      return late[static_cast<std::size_t>(a)] > late[static_cast<std::size_t>(b)];
    });
    for (const int i : order) {
      if (Clock::now() >= end || late[static_cast<std::size_t>(i)] == 0) break;
      call(i, until());
      protected_[static_cast<std::size_t>(i)] = 1;
    }
    std::fill(protected_.begin(), protected_.end(), 0);
  }
  while (Clock::now() < end) {
    const int train = draw(random);
    if (train < 0) return;
    call(train, until());
  }
}

}  // namespace rail_recovery
