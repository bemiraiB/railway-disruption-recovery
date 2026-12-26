// session_pricing.cpp
//
// Purpose:
//   Connect adaptive resource pricing to LnsSession: describe the trains,
//   run the pricing loop and adopt its plan when it is better.
//
// Inputs:
//   The session's trains, clock and current plan; a PricingRequest.
//
// Outputs:
//   A PricingResult; the session's plan and reservations change when the new
//   plan is feasible and has less total delay.
//
// Example:
//   PricingResult result = session.run_pricing(PricingRequest{});

#include <algorithm>
#include <chrono>
#include <utility>
#include <vector>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/pricing/resource_pricing.hpp"
#include "rail_recovery/pricing/timetable_start.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

}  // namespace

PricedTrain LnsSession::priced_train(int agent, int index) const {
  const AgentSpec& spec = agents_[agent];
  return {index, spec.status == AgentStatus::kOffMap, start_state(agent), current_time_,
          spec.earliest_move_time, spec.target_cell, &distances(spec.target_cell)};
}

std::vector<PricedTrain> LnsSession::priced_trains() const {
  std::vector<PricedTrain> trains;
  trains.reserve(active_.size());
  for (const int i : active_) {
    trains.push_back(priced_train(i, static_cast<int>(trains.size())));
  }
  return trains;
}

PricingResult LnsSession::run_pricing(const PricingRequest& request) {
  const auto start = Clock::now();
  PricingResult result;
  const bool has_plan = initialized_;
  result.delay_before = result.delay_after = has_plan ? total_delay() : -1;

  const std::vector<PricedTrain> trains = priced_trains();
  std::vector<Path> first_paths;
  if (request.start == PricingStart::kTimetable) {
    for (const int i : active_) first_paths.push_back(shifted_timetable(agents_[i], current_time_));
  }

  ResourcePricing pricing(*graph_, trains, current_time_, horizon_, stay_at_target(),
                          request, random_);
  result.feasible = pricing.run(std::move(first_paths));
  result.rounds = pricing.rounds();
  result.searches = pricing.searches();
  result.expansions = pricing.expansions();
  result.perturbations = pricing.perturbations();
  result.overloads_at_start = pricing.overloads_at_start();
  result.overloads_at_end = static_cast<int>(pricing.prices().num_overloaded());
  result.start_seconds = pricing.start_seconds();

  std::vector<Path> plan = pricing.paths();
  if (has_plan) {
    for (const int i : active_) reservations_.remove_path(i, paths_[i]);
  }
  if (!result.feasible && request.repair_seconds > 0 && !stay_at_target() &&
      pricing.complete()) {
    const double used = std::chrono::duration<double>(Clock::now() - start).count();
    result.feasible = result.repaired =
        repair_clashes(trains, plan, pricing.clashing_groups(),
                       std::max(request.repair_seconds, request.max_seconds - used));
  }
  if (result.feasible) {
    long long delay = 0;
    for (std::size_t k = 0; k < active_.size(); ++k) {
      delay += static_cast<long long>(plan[k].arrival_time()) - free_flow_[active_[k]];
    }
    result.delay_found = delay;
    if (!has_plan || delay < result.delay_before) {
      result.adopted = true;
      result.delay_after = delay;
      for (std::size_t k = 0; k < active_.size(); ++k) paths_[active_[k]] = std::move(plan[k]);
    }
  }
  // ReservationTable rejects clashing paths, so this also proves that the plan has no two
  // trains in one cell.
  if (has_plan || result.adopted) {
    for (const int i : active_) reservations_.add_path(i, paths_[i]);
  }
  if (result.adopted && has_plan) {
    sum_of_costs_ = 0;
    for (const int i : active_) sum_of_costs_ += paths_[i].arrival_time();
  } else if (result.adopted) {
    finish_first_plan();
  }
  result.seconds = std::chrono::duration<double>(Clock::now() - start).count();
  (has_plan ? segment_seconds_ : initial_seconds_) += result.seconds;
  return result;
}

}  // namespace rail_recovery
