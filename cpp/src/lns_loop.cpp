// LnsSession: the LNS loop (destroy a group, replan it, keep or undo).
//
// Purpose:
//   Run bounded LNS segments. Each iteration picks a group of trains with the
//   requested neighbourhood rule, removes their paths, replans them one by one
//   with prioritized planning in the requested order, and keeps the new paths
//   only when the acceptance rule of the search mode allows it:
//     kOriginal (MAPF-LNS): strictly cheaper; replanning stops early once the
//       partial cost reaches the old cost or the per-iteration time limit passes.
//     kLegacy: not more expensive; every train of the group is replanned.
//   With the adaptive rule, the weight of the rule used is updated afterwards.
//
// Inputs:
//   A SegmentRequest (group size, rule, order, mode, limits).
//
// Outputs:
//   A SegmentResult; the session's plans, counters and adaptive weights change.
//
// Example:
//   SegmentRequest request;
//   request.max_iterations = 50;
//   SegmentResult result = session.run(request);

#include <algorithm>
#include <chrono>
#include <optional>
#include <stdexcept>
#include <utility>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/pricing/price_table.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

double seconds_since(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}

// The interval search and its copy of the reservations, connected to a session while alive.
struct FastSearch {
  FastSearch(const RailGraph& graph, int current_time, int horizon, ReservationTable& table,
             IntervalSearch** user)
      : prices(graph, current_time, kCostUnit, /*stay_at_target=*/false),
        search(graph, prices, horizon),
        table_(table),
        user_(user) {
    search.forbid_clashes(true);
    table_.set_mirror(&prices);
    *user_ = &search;
  }
  ~FastSearch() {
    table_.set_mirror(nullptr);
    *user_ = nullptr;
  }
  FastSearch(const FastSearch&) = delete;
  FastSearch& operator=(const FastSearch&) = delete;

  PriceTable prices;
  IntervalSearch search;

 private:
  ReservationTable& table_;
  IntervalSearch** user_;
};

}  // namespace

bool LnsSession::replan_group(const std::vector<int>& group, const SegmentRequest& request,
                              long long old_cost, long long* new_cost, bool* failed) {
  const bool original = request.mode == SearchMode::kOriginal;
  const Clock::time_point start = Clock::now();
  *new_cost = 0;
  *failed = false;
  for (const int i : group) {
    if (original && seconds_since(start) >= request.replan_seconds) {
      *failed = true;
      return false;
    }
    std::optional<Path> path = plan_single(i);
    if (!path) {
      *failed = true;
      return false;
    }
    paths_[i] = std::move(*path);
    reservations_.add_path(i, paths_[i]);
    *new_cost += paths_[i].arrival_time();
    // MAPF-LNS gives up on a group as soon as it cannot end up strictly cheaper.
    if (original && *new_cost >= old_cost) {
      *failed = true;
      return false;
    }
  }
  return original ? *new_cost < old_cost : *new_cost <= old_cost;
}

SegmentResult LnsSession::run(const SegmentRequest& request) {
  if (!initialized_) throw std::logic_error("LnsSession: run() before initialize()");
  if (request.group_size < 1) {
    throw std::invalid_argument("SegmentRequest: group_size must be >= 1");
  }
  const Clock::time_point start = Clock::now();
  std::optional<FastSearch> fast;
  if (request.search == LnsSearch::kInterval) {
    if (stay_at_target()) {
      throw std::invalid_argument("SegmentRequest: the interval search needs trains that leave");
    }
    fast.emplace(*graph_, current_time_, horizon_, reservations_, &interval_search_);
    for (const int i : active_) fast->prices.insert(paths_[i]);
  }
  random_ties_ = request.mode == SearchMode::kOriginal;
  SegmentResult result;
  long long delay = total_delay();
  result.delay_before = delay;

  const int group_size = std::min<int>(request.group_size, static_cast<int>(active_.size()));
  std::vector<Path> saved;
  while (group_size > 0) {
    if (request.stop_at_zero_delay && delay == 0) break;
    if (request.max_iterations >= 0 && result.iterations >= request.max_iterations) break;
    if (seconds_since(start) >= request.max_seconds) break;
    ++result.iterations;
    ++iterations_;

    std::vector<int> group = select_neighbourhood(group_size, request.neighbourhood, request.mode);
    if (group.empty()) {
      // MAPF-LNS skips the iteration; an empty map-based group still counts as no gain.
      if (request.neighbourhood == NeighbourhoodStrategy::kAdaptive &&
          last_rule_ == kRuleMapBased) {
        update_adaptive_weight(last_rule_, 0, 1);
      }
      ++result.skipped;
      continue;
    }
    order_group(group, request.order);

    long long old_cost = 0;
    saved.clear();
    for (const int i : group) {
      old_cost += paths_[i].arrival_time();
      saved.push_back(paths_[i]);
      reservations_.remove_path(i, paths_[i]);
      paths_[i] = Path{};
    }

    long long new_cost = 0;
    bool failed = false;
    const bool keep = replan_group(group, request, old_cost, &new_cost, &failed);
    if (request.neighbourhood == NeighbourhoodStrategy::kAdaptive) {
      update_adaptive_weight(last_rule_, keep ? old_cost - new_cost : 0,
                             static_cast<int>(group.size()));
    }

    if (keep) {
      ++result.accepted;
      sum_of_costs_ += new_cost - old_cost;
      if (new_cost < old_cost) {
        delay = total_delay();
        const double now = initial_seconds_ + segment_seconds_ + seconds_since(start);
        result.improvements.push_back({now, iterations_, delay, sum_of_costs_});
      }
    } else {
      if (failed) ++result.failed;
      // Remove every new path before restoring any old one.
      for (const int i : group) {
        if (!paths_[i].empty()) reservations_.remove_path(i, paths_[i]);
      }
      for (std::size_t g = 0; g < group.size(); ++g) {
        const int i = group[g];
        paths_[i] = std::move(saved[g]);
        reservations_.add_path(i, paths_[i]);
      }
    }
  }

  result.delay_after = delay;
  result.seconds = seconds_since(start);
  segment_seconds_ += result.seconds;
  return result;
}

}  // namespace rail_recovery
