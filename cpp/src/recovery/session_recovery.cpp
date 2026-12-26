// session_recovery.cpp
//
// Purpose:
//   Connect safe-mix and its rivals to LnsSession: give them the late timetable and the
//   safe plan, and adopt their plan when it has less delay.
//
// Inputs:
//   A session that holds the safe (delay-propagation) plan; a RecoveryRequest.
//
// Outputs:
//   A RecoveryResult; the session's plan changes when a better valid one was found.
//
// Example:
//   session.initialize(InitialSolution::kDelayPropagation, 2000000);
//   RecoveryResult result = session.run_recovery(RecoveryRequest{});

#include <algorithm>
#include <chrono>
#include <optional>
#include <stdexcept>
#include <utility>
#include <vector>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/pricing/resource_pricing.hpp"
#include "rail_recovery/pricing/timetable_start.hpp"
#include "rail_recovery/recovery/collision_search.hpp"
#include "rail_recovery/recovery/mix_improver.hpp"
#include "rail_recovery/recovery/push_repair.hpp"
#include "rail_recovery/recovery/safe_mix.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

double seconds_since(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}

// Arrival of a train that is alone on the map.
int earliest_arrival(const PricedTrain& train) {
  const int distance = (*train.distances)[static_cast<std::size_t>(train.start_state)];
  const int ready = std::max(train.start_time + 1, train.earliest_move_time);
  return (train.off_map ? ready : ready - 1) + distance;
}

}  // namespace

long long LnsSession::plan_delay(const std::vector<Path>& plan) const {
  long long delay = 0;
  for (std::size_t k = 0; k < active_.size(); ++k) {
    delay += static_cast<long long>(plan[k].arrival_time()) - free_flow_[active_[k]];
  }
  return delay;
}

bool LnsSession::adopt_if_better(std::vector<Path> plan) {
  if (plan_delay(plan) >= total_delay()) return false;
  // ReservationTable rejects clashing paths, so this also proves that the plan is valid.
  for (const int i : active_) reservations_.remove_path(i, paths_[i]);
  sum_of_costs_ = 0;
  for (std::size_t k = 0; k < active_.size(); ++k) {
    const int i = active_[k];
    paths_[i] = std::move(plan[k]);
    reservations_.add_path(i, paths_[i]);
    sum_of_costs_ += paths_[i].arrival_time();
  }
  return true;
}

std::vector<Path> LnsSession::safe_mix(const RecoveryRequest& request, RecoveryResult* result) {
  const Clock::time_point start = Clock::now();
  const std::vector<PricedTrain> trains = priced_trains();
  std::vector<Path> late_timetable;
  std::vector<Path> safe_plan;
  for (const int i : active_) {
    late_timetable.push_back(shifted_timetable(agents_[i], current_time_));
    safe_plan.push_back(paths_[i]);
  }
  const std::vector<int> walls = breakdown_walls(graph_->num_cells(), trains, current_time_);
  const std::vector<int>* used_walls = request.walls ? &walls : nullptr;
  SafeMix mixer(*graph_, trains, safe_plan, used_walls,
                {current_time_, horizon_, request.max_pushes});
  std::vector<Path> best;
  const auto mix = [&](const std::vector<Path>& wish) {
    std::optional<std::vector<Path>> plan =
        mixer.run(wish, random_, request.max_seconds - seconds_since(start));
    result->searches += mixer.searches();
    if (!plan) return false;
    if (++result->mixes == 1) {
      result->first_plan_seconds = elapsed_seconds() + seconds_since(start);
      result->clashes_at_start = mixer.clashing_pairs();
    }
    if (best.empty() || plan_delay(*plan) < plan_delay(best)) {
      best = std::move(*plan);
      result->safe_paths = mixer.safe_paths();
      result->pushes = mixer.pushes();
    }
    return true;
  };

  // Everything but the first mix leaves the improvement its time.
  const double until = request.max_seconds - request.improve_seconds;
  if (request.method == RecoveryMethod::kSafeMix) {
    bool more = true;
    while (more && result->mixes < request.mixes) {
      std::vector<Path> wish = late_timetable;
      if (request.patience > 0 && result->mixes > 0) {
        CollisionSearch search(*graph_, trains, used_walls, current_time_, horizon_, random_);
        search.run(std::move(wish), request.group_size, until - seconds_since(start),
                   request.patience);
        result->rounds += search.rounds();
        result->searches += search.searches();
        wish = search.paths();
      }
      more = mix(wish) && seconds_since(start) < until;
    }
    result->complete = result->mixes > 0;
  } else {
    // Prices improve the clashing plan; every mix_every_seconds it is made valid by a mix.
    PricingRequest pricing_request = request.pricing;
    pricing_request.search = SearchKind::kInterval;  // the only search that knows walls
    pricing_request.max_seconds = until - seconds_since(start);
    pricing_request.repair_seconds = 0.0;
    ResourcePricing pricing(*graph_, trains, current_time_, horizon_, /*stay_at_target=*/false,
                            pricing_request, random_);
    pricing.use_walls(used_walls);
    bool more = pricing.start(late_timetable);
    while (more && !result->complete) {
      more = pricing.complete() && mix(pricing.paths()) && seconds_since(start) < until;
      if (more && pricing.improve(pricing.elapsed() + request.mix_every_seconds)) {
        result->complete = mix(pricing.paths());  // no clash is left: the mix changes nothing
      }
    }
    result->rounds = pricing.rounds();
    result->searches += pricing.searches();
  }

  const double left = std::min(request.improve_seconds, request.max_seconds - seconds_since(start));
  if (left <= 0) return best;
  if (best.empty() || plan_delay(best) > total_delay()) best = safe_plan;
  std::vector<int> aims;
  for (const int i : active_) aims.push_back(agents_[i].reference_path.arrival_time());
  if (request.improve_with_push) {
    for (std::size_t k = 0; k < aims.size(); ++k) aims[k] = std::max(aims[k], earliest_arrival(trains[k]));
    PushRepair repair(*graph_, trains, used_walls, current_time_, horizon_, std::move(best),
                      std::move(aims), request.push);
    repair.run(random_, left);
    result->improve_rounds = repair.calls();
    result->improve_kept = repair.kept();
    return repair.plan();
  }
  MixImprover improver(*graph_, trains, used_walls,
                       {current_time_, horizon_, request.max_pushes}, std::move(best),
                       std::move(aims), request.lowest_price, request.highest_price);
  improver.run(random_, left);
  result->improve_rounds = improver.rounds();
  result->improve_kept = improver.kept();
  result->searches += improver.searches();
  return improver.plan();
}

std::vector<Path> LnsSession::collision_search(const RecoveryRequest& request,
                                               RecoveryResult* result) {
  const Clock::time_point start = Clock::now();
  const std::vector<PricedTrain> trains = priced_trains();
  const std::vector<int> walls = breakdown_walls(graph_->num_cells(), trains, current_time_);
  std::vector<Path> late_timetable;
  for (const int i : active_) late_timetable.push_back(shifted_timetable(agents_[i], current_time_));
  CollisionSearch search(*graph_, trains, request.walls ? &walls : nullptr, current_time_,
                         horizon_, random_);
  result->complete = search.run(std::move(late_timetable), request.group_size,
                                request.max_seconds - seconds_since(start));
  result->clashes_at_start = search.clashing_pairs_at_start();
  result->clashes_at_end = search.clashing_pairs();
  result->rounds = search.rounds();
  result->searches = search.searches();
  if (!result->complete) return {};
  result->first_plan_seconds = elapsed_seconds() + seconds_since(start);
  return search.paths();
}

std::vector<Path> LnsSession::push_repair(const RecoveryRequest& request, RecoveryResult* result) {
  const Clock::time_point start = Clock::now();
  const std::vector<PricedTrain> trains = priced_trains();
  const std::vector<int> walls = breakdown_walls(graph_->num_cells(), trains, current_time_);
  std::vector<Path> safe_plan;
  std::vector<int> aims;
  for (std::size_t k = 0; k < active_.size(); ++k) {
    const int i = active_[k];
    safe_plan.push_back(paths_[i]);
    // The same aim as in repeated safe-mix: the timetable, or later when it cannot make that.
    aims.push_back(std::max(agents_[i].reference_path.arrival_time(), earliest_arrival(trains[k])));
  }
  PushRepair repair(*graph_, trains, request.walls ? &walls : nullptr, current_time_, horizon_,
                    std::move(safe_plan), std::move(aims), request.push);
  repair.run(random_, request.max_seconds - seconds_since(start));
  result->complete = true;
  result->first_plan_seconds = elapsed_seconds();  // the safe plan
  result->pushes = repair.pushes();
  result->searches = repair.searches();
  result->improve_rounds = repair.calls();
  result->improve_kept = repair.kept();
  return repair.plan();
}

RecoveryResult LnsSession::run_recovery(const RecoveryRequest& request) {
  if (!initialized_) throw std::logic_error("run_recovery: call initialize() first");
  if (stay_at_target()) {
    throw std::logic_error("run_recovery: only for trains that leave the map at their target");
  }
  if (request.mixes < 1 || request.max_pushes < 0 || request.group_size < 1 ||
      !(request.mix_every_seconds > 0) || !(request.lowest_price > 0) ||
      request.highest_price < request.lowest_price) {
    throw std::invalid_argument("run_recovery: a limit is out of range");
  }
  const Clock::time_point start = Clock::now();
  RecoveryResult result;
  result.delay_before = total_delay();
  if (request.method == RecoveryMethod::kPartialReplan) {
    partial_replan(request, &result);
  } else {
    std::vector<Path> plan = request.method == RecoveryMethod::kCollisionSearch
                                 ? collision_search(request, &result)
                             : request.method == RecoveryMethod::kPush
                                 ? push_repair(request, &result)
                                 : safe_mix(request, &result);
    result.adopted = !plan.empty() && adopt_if_better(std::move(plan));
  }
  result.delay_after = total_delay();
  result.seconds = seconds_since(start);
  segment_seconds_ += result.seconds;
  return result;
}

}  // namespace rail_recovery
