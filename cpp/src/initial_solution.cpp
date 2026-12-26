// LnsSession: the three ways to build the first feasible plan.
//
// Purpose:
//   Build a conflict-free plan before LNS starts: from scratch by prioritized
//   planning, by delay propagation from the previous plan, or (classic MAPF
//   grids only) by Parallel Push and Swap, as MAPF-LNS does on crowded maps.
//   Prioritized planning follows MAPF-LNS in kOriginal mode (random orders,
//   retried until one succeeds or the time limit passes) and our earlier rule
//   in kLegacy mode (a heuristic order, then at most 10 random orders).
//
// Inputs:
//   The session's trains (and their reference paths for delay propagation),
//   its random generator and its A* expansion limit.
//
// Outputs:
//   Fills the session's paths and reservation table; returns false (and an
//   error message for delay propagation) when no plan is found.
//
// Example:
//   // Called by LnsSession::initialize(); not used directly.
//   session.initialize(InitialSolution::kDelayPropagation, 2000000);

#include <algorithm>
#include <chrono>
#include <optional>
#include <string>
#include <utility>

#include "rail_recovery/delay_propagation.hpp"
#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/push_and_swap.hpp"

namespace rail_recovery {
namespace {

constexpr int kPrioritizedAttempts = 10;    // legacy mode
constexpr int kOriginalAttempts = 100000;  // MAPF-LNS mode; bounded by time in practice

}  // namespace

bool LnsSession::build_prioritized(SearchMode mode, double max_seconds) {
  const auto start = std::chrono::steady_clock::now();
  const auto elapsed = [&]() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
  };
  std::vector<int> order = active_;
  if (mode == SearchMode::kLegacy) {
    // Legacy: earliest departure first, then shortest trip; random orders on retries.
    std::sort(order.begin(), order.end(), [&](int a, int b) {
      const int travel_a = free_flow_[a] - agents_[a].earliest_move_time;
      const int travel_b = free_flow_[b] - agents_[b].earliest_move_time;
      if (agents_[a].earliest_move_time != agents_[b].earliest_move_time) {
        return agents_[a].earliest_move_time < agents_[b].earliest_move_time;
      }
      if (travel_a != travel_b) return travel_a < travel_b;
      return a < b;
    });
  }
  // MAPF-LNS: a fresh random order on every attempt, until one succeeds or time runs out.
  const int max_attempts = mode == SearchMode::kLegacy ? kPrioritizedAttempts : kOriginalAttempts;
  for (int attempt = 0; attempt < max_attempts; ++attempt) {
    if (mode == SearchMode::kOriginal) {
      if (attempt > 0 && elapsed() >= max_seconds) break;
      random_.shuffle(order);
    } else if (attempt > 0) {
      random_.shuffle(order);
    }
    bool ok = true;
    for (const int i : order) {
      std::optional<Path> path = plan_single(i);
      if (!path) {
        ok = false;
        break;
      }
      paths_[i] = std::move(*path);
      reservations_.add_path(i, paths_[i]);
    }
    if (ok) return true;
    for (const int i : order) {
      if (!paths_[i].empty()) reservations_.remove_path(i, paths_[i]);
      paths_[i] = Path{};
    }
  }
  return false;
}

bool LnsSession::build_push_and_swap(double max_seconds, std::string* error) {
  if (!reservations_.stay_at_target() || !graph_->heading_free()) {
    *error = "push and swap needs a classic MAPF grid (agents stay at targets, no headings)";
    return false;
  }
  std::vector<int> order = active_;
  random_.shuffle(order);  // MAPF-LNS shuffles the agents before PPS
  std::vector<int> starts, goals;
  for (const int i : order) {
    if (agents_[i].status != AgentStatus::kOnMap) {
      *error = "push and swap needs every agent on the map";
      return false;
    }
    starts.push_back(state_cell(agents_[i].current_state));
    goals.push_back(agents_[i].target_cell);
  }
  const auto plans = push_and_swap(*graph_, starts, goals, max_seconds);
  if (!plans) {
    *error = "push and swap found no plan";
    return false;
  }
  return adopt_cell_plans(order, *plans, error);
}

bool LnsSession::adopt_cell_plans(const std::vector<int>& order,
                                  const std::vector<std::vector<int>>& plans,
                                  std::string* error) {
  std::vector<Path> built;
  for (std::size_t k = 0; k < order.size(); ++k) {
    const int i = order[k];
    const std::vector<int>& cells = plans[k];
    if (cells.empty() || agents_[i].status != AgentStatus::kOnMap ||
        cells.front() != state_cell(agents_[i].current_state) ||
        cells.back() != agents_[i].target_cell) {
      *error = "plan of train " + std::to_string(agents_[i].id) +
               " must start at its cell and end at its target";
      return false;
    }
    Path path;
    path.start_time = current_time_;
    path.states.push_back(agents_[i].current_state);
    for (std::size_t t = 1; t < cells.size(); ++t) {
      int state = path.states.back();
      if (state_cell(state) != cells[t]) {
        const std::vector<int>& next = graph_->successors(state);
        const int cell = cells[t];
        auto it = std::find_if(next.begin(), next.end(),
                               [cell](int s) { return state_cell(s) == cell; });
        if (it == next.end()) {
          *error = "plan of train " + std::to_string(agents_[i].id) + " leaves the tracks";
          return false;
        }
        state = *it;
      }
      path.states.push_back(state);
    }
    built.push_back(std::move(path));
  }
  for (std::size_t k = 0; k < order.size(); ++k) {
    paths_[order[k]] = std::move(built[k]);
    reservations_.add_path(order[k], paths_[order[k]]);
  }
  return true;
}

bool LnsSession::build_delay_propagation(std::string* error) {
  int latest_reference = current_time_;
  for (const int i : active_) {
    if (!agents_[i].reference_path.empty()) {
      latest_reference = std::max(latest_reference, agents_[i].reference_path.arrival_time());
    }
  }
  // Generous guard against deadlock; a correct input never comes close.
  const int max_time = std::max(horizon_, latest_reference) * 4 + 100;
  std::optional<std::vector<Path>> paths =
      propagate_delays(*graph_, agents_, current_time_, max_time, error);
  if (!paths) return false;
  for (const int i : active_) {
    paths_[i] = std::move((*paths)[i]);
    reservations_.add_path(i, paths_[i]);
  }
  return true;
}

}  // namespace rail_recovery
