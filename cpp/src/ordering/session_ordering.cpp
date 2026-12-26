// session_ordering.cpp
//
// Purpose:
//   Connect the train-order search to LnsSession: describe the trains, run the search on the
//   current plan and adopt the better plan.
//
// Inputs:
//   The session's trains, clock and current plan; an OrderingRequest.
//
// Outputs:
//   An OrderingResult; the session's plan and reservations change when delay went down.
//
// Example:
//   OrderingResult result = session.run_ordering(OrderingRequest{});

#include <algorithm>
#include <chrono>
#include <optional>
#include <stdexcept>
#include <utility>
#include <vector>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/ordering/order_search.hpp"

namespace rail_recovery {

OrderingResult LnsSession::run_ordering(const OrderingRequest& request) {
  if (!initialized_) throw std::logic_error("run_ordering: call initialize() first");
  if (stay_at_target()) {
    throw std::logic_error("run_ordering: only for trains that leave the map at their target");
  }
  if (!(request.max_seconds > 0) || request.hot <= 0 || request.cold <= 0) {
    throw std::invalid_argument("run_ordering: time and temperatures must be positive");
  }
  const auto start = std::chrono::steady_clock::now();
  std::vector<TrainTask> tasks;
  std::vector<Path> plan;
  for (const int i : active_) {
    const AgentSpec& spec = agents_[i];
    tasks.push_back({spec.status == AgentStatus::kOffMap, start_state(i), current_time_,
                     spec.earliest_move_time, spec.target_cell, free_flow_[i],
                     &distances(spec.target_cell)});
    plan.push_back(paths_[i]);
  }
  const auto used = [&] {
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
  };
  std::optional<OrderSearch> search;
  try {
    search.emplace(*graph_, tasks, plan, random_);
  } catch (const std::runtime_error&) {  // a rotation that cannot be planned another way
    OrderingResult unchanged;
    unchanged.delay_before = unchanged.delay_after = total_delay();
    unchanged.seconds = used();
    segment_seconds_ += unchanged.seconds;
    return unchanged;
  }
  OrderingRequest timed = request;
  timed.max_seconds = std::max(1e-6, request.max_seconds - used());
  OrderingResult result = search->run(timed);
  const long long before = total_delay();
  std::vector<Path> better = search->best_paths();
  if (result.delay_after < before) {
    // ReservationTable rejects clashing paths, so this also proves that the plan is safe.
    for (const int i : active_) reservations_.remove_path(i, paths_[i]);
    sum_of_costs_ = 0;
    for (std::size_t k = 0; k < active_.size(); ++k) {
      const int i = active_[k];
      paths_[i] = std::move(better[k]);
      reservations_.add_path(i, paths_[i]);
      sum_of_costs_ += paths_[i].arrival_time();
    }
  }
  result.delay_before = before;
  result.delay_after = total_delay();
  result.seconds = used();
  segment_seconds_ += result.seconds;
  return result;
}

}  // namespace rail_recovery
