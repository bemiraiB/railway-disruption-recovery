// partial_replan.cpp
//
// Purpose:
//   Rebuild, as a rival, the partial replanning of the winning Flatland 2020 entry (Li et al.,
//   "Scalable Rail Planning and Replanning", ICAPS 2021): after a breakdown keep the order of
//   the trains, then replan one by one the trains that pass an intersection after the
//   broken-down train does, in the order in which they come. Written from the paper.
//
// Inputs:
//   A session that holds the delay-propagation plan; the time limit of a RecoveryRequest.
//
// Outputs:
//   A plan that is never worse: a train keeps its old path when the new one arrives later.
//
// Example:
//   partial_replan(request, &result);

#include <algorithm>
#include <chrono>
#include <map>
#include <optional>
#include <utility>
#include <vector>

#include "rail_recovery/lns_session.hpp"

namespace rail_recovery {

void LnsSession::partial_replan(const RecoveryRequest& request, RecoveryResult* result) {
  using Clock = std::chrono::steady_clock;
  const Clock::time_point start = Clock::now();
  // For every affected train the first time it passes a shared intersection.
  std::map<int, int> affected;
  for (const int broken : active_) {
    const AgentSpec& spec = agents_[broken];
    if (spec.status != AgentStatus::kOnMap || spec.earliest_move_time <= current_time_ + 1) {
      continue;
    }
    affected[broken] = current_time_;
    const Path& path = paths_[broken];
    int previous = -1;
    for (int time = path.start_time; time <= path.arrival_time(); ++time) {
      const int cell = state_cell(path.state_at(time));
      if (cell == previous) continue;
      previous = cell;
      if (graph_->cell_neighbours(cell).size() < 3) continue;
      for (int later = time + 1; later <= reservations_.last_path_time(cell); ++later) {
        const int other = reservations_.path_occupant(cell, later);
        if (other < 0 || other == broken) continue;
        const auto known = affected.emplace(other, later);
        if (!known.second) known.first->second = std::min(known.first->second, later);
      }
    }
  }
  std::vector<std::pair<int, int>> order;  // (time, train)
  for (const auto& [train, time] : affected) order.emplace_back(time, train);
  std::sort(order.begin(), order.end());

  result->complete = true;
  for (const auto& [time, train] : order) {
    if (std::chrono::duration<double>(Clock::now() - start).count() >= request.max_seconds) {
      result->complete = false;
      break;
    }
    reservations_.remove_path(train, paths_[train]);
    std::optional<Path> path = plan_single(train);
    ++result->searches;
    if (path && path->arrival_time() < paths_[train].arrival_time()) {
      sum_of_costs_ += path->arrival_time() - paths_[train].arrival_time();
      paths_[train] = std::move(*path);
      result->adopted = true;
    }
    reservations_.add_path(train, paths_[train]);
  }
  result->first_plan_seconds = elapsed_seconds();
}

}  // namespace rail_recovery
