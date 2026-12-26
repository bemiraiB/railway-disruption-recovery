// LnsSession: the two ways to build the first feasible plan.
//
// Purpose:
//   Build a conflict-free plan before LNS starts, either from scratch by
//   prioritized planning or by delay propagation from the previous plan.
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
