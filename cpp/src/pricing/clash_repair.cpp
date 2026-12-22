// clash_repair.cpp
//
// Purpose:
//   Turn a priced plan with a few clashes left into a valid plan (our
//   addition to MAPF-ARP, used when the time runs out). Trains are taken out
//   until no clash is left, trains still off the map first, and are then
//   planned again one by one around the trains that stay. When one of them
//   finds no route, the trains that come near its priced route follow.
//
// Inputs:
//   Paths by position in the session's active trains, the groups of trains
//   that clash, and a time limit.
//
// Outputs:
//   True and a clash-free plan, or false. The session's reservations are used
//   as a scratch pad and hold no path of an active train afterwards.
//
// Example:
//   bool valid = repair_clashes(plan, pricing.clashing_groups(), 1.0);

#include <algorithm>
#include <chrono>
#include <optional>
#include <set>
#include <utility>
#include <vector>

#include "rail_recovery/lns_session.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

// Trains to take out so that every group keeps at most one: always the train off the map
// that clashes most, and trains on the map only when no other choice is left.
std::vector<int> trains_to_replan(std::vector<std::set<int>> clashes_with,
                                  const std::vector<char>& off_map) {
  std::vector<int> chosen;
  while (true) {
    int worst = -1;
    for (std::size_t k = 0; k < clashes_with.size(); ++k) {
      if (clashes_with[k].empty()) continue;
      const auto rank = [&](std::size_t train) {
        return std::make_pair(off_map[train], clashes_with[train].size());
      };
      if (worst < 0 || rank(k) > rank(static_cast<std::size_t>(worst))) worst = static_cast<int>(k);
    }
    if (worst < 0) return chosen;
    for (const int other : clashes_with[static_cast<std::size_t>(worst)]) {
      clashes_with[static_cast<std::size_t>(other)].erase(worst);
    }
    clashes_with[static_cast<std::size_t>(worst)].clear();
    chosen.push_back(worst);
  }
}

// Whether `other` visits a cell of `path` within `reach` time steps of it.
bool comes_near(const Path& path, const Path& other, int reach) {
  const int first = std::max(path.start_time, other.start_time - reach);
  const int last = std::min(path.arrival_time(), other.arrival_time() + reach);
  for (int time = first; time <= last; ++time) {
    const int cell = state_cell(path.state_at(time));
    for (int t = std::max(other.start_time, time - reach);
         t <= std::min(other.arrival_time(), time + reach); ++t) {
      if (state_cell(other.state_at(t)) == cell) return true;
    }
  }
  return false;
}

}  // namespace

bool LnsSession::repair_clashes(std::vector<Path>& plan,
                                const std::vector<std::vector<int>>& groups,
                                double max_seconds) {
  const Clock::time_point start = Clock::now();
  std::vector<std::set<int>> clashes_with(plan.size());
  for (const std::vector<int>& group : groups) {
    for (const int a : group) {
      for (const int b : group) {
        if (a != b) clashes_with[static_cast<std::size_t>(a)].insert(b);
      }
    }
  }
  std::vector<char> off_map(plan.size(), 0);
  for (std::size_t k = 0; k < plan.size(); ++k) {
    off_map[k] = agents_[active_[k]].status == AgentStatus::kOffMap ? 1 : 0;
  }
  std::vector<int> order = trains_to_replan(std::move(clashes_with), off_map);
  random_.shuffle(order);
  // Trains on the map block others where they stand, so they go first.
  std::stable_partition(order.begin(), order.end(),
                        [&](int k) { return off_map[static_cast<std::size_t>(k)] == 0; });

  const std::vector<Path> priced = plan;
  for (const int k : order) plan[static_cast<std::size_t>(k)] = Path{};
  for (std::size_t k = 0; k < plan.size(); ++k) {
    if (!plan[k].empty()) reservations_.add_path(active_[k], plan[k]);
  }
  bool solved = false;
  int reach = 4;
  while (!solved) {
    std::size_t done = 0;
    bool in_time = true;
    for (; done < order.size(); ++done) {
      in_time = std::chrono::duration<double>(Clock::now() - start).count() < max_seconds;
      const std::size_t k = static_cast<std::size_t>(order[done]);
      std::optional<Path> path = in_time ? plan_single(active_[k]) : std::nullopt;
      if (!path) break;
      plan[k] = std::move(*path);
      reservations_.add_path(active_[k], plan[k]);
    }
    solved = done == order.size();
    if (solved) break;
    for (std::size_t j = 0; j < done; ++j) {
      const std::size_t k = static_cast<std::size_t>(order[j]);
      reservations_.remove_path(active_[k], plan[k]);
      plan[k] = Path{};
    }
    if (!in_time) break;
    // Give the train that found no route the first choice. When it had it already, the
    // trains that stayed block it: take out those that come near its priced route.
    const std::size_t stuck = static_cast<std::size_t>(order[done]);
    std::rotate(order.begin(), order.begin() + static_cast<std::ptrdiff_t>(done),
                order.begin() + static_cast<std::ptrdiff_t>(done) + 1);
    if (done > 0) continue;
    const std::size_t before = order.size();
    for (std::size_t k = 0; k < plan.size(); ++k) {
      if (plan[k].empty() || !comes_near(priced[stuck], plan[k], reach)) continue;
      reservations_.remove_path(active_[k], plan[k]);
      plan[k] = Path{};
      order.push_back(static_cast<int>(k));
    }
    std::stable_partition(order.begin() + 1, order.end(),
                          [&](int k) { return off_map[static_cast<std::size_t>(k)] == 0; });
    if (order.size() == before && reach > horizon_) break;
    reach *= 4;
  }
  for (std::size_t k = 0; k < plan.size(); ++k) {
    if (!plan[k].empty()) reservations_.remove_path(active_[k], plan[k]);
  }
  return solved;
}

}  // namespace rail_recovery
