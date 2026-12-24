// Adaptive resource pricing (MAPF-ARP, Algorithm 1) for trains.
//
// Start from a plan that may clash. Then repeat: draw one overloaded resource
// at random, take its users off the map, raise its price and replan just those
// trains, one by one in random order, with the priced search. A clash that
// keeps coming back gets dearer until some train waits or takes another route.
// When the search is stuck, all prices grow and a random share of the clashing
// trains is replanned. The plan is feasible once nothing is overloaded.
//
// All parts of the paper are here. The two parts about targets (target prices
// and hard targets) act only when agents stay at their targets, as robots do;
// a train leaves the map on arrival, so its target never stays blocked.
//
// Purpose:
//   Declare the pricing loop.
//
// Inputs:
//   The rail graph, the trains, a horizon, a PricingRequest, a random
//   generator and, for a timetable start, the first paths.
//
// Outputs:
//   Paths by train index and the counters of a PricingResult.
//
// Example:
//   ResourcePricing pricing(graph, trains, horizon, false, request, random);
//   bool feasible = pricing.run({});

#pragma once

#include <chrono>
#include <memory>
#include <vector>

#include "rail_recovery/pricing/hard_targets.hpp"
#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/priced_search.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/pricing/section_prices.hpp"
#include "rail_recovery/random.hpp"

namespace rail_recovery {

class ResourcePricing {
 public:
  ResourcePricing(const RailGraph& graph, std::vector<PricedTrain> trains, int first_time,
                  int horizon, bool stay_at_target, const PricingRequest& request,
                  Random& random);
  ResourcePricing(const ResourcePricing&) = delete;  // members refer to each other
  ResourcePricing& operator=(const ResourcePricing&) = delete;

  // Runs until the plan is feasible or a limit of the request is reached. `first_paths` is
  // the plan to start from; when empty every train is planned from its start (the paper).
  // Returns true when the plan is feasible.
  bool run(std::vector<Path> first_paths);
  // The same in two parts, so that a caller can look at the plan in between: start() makes
  // the first plan (false when that failed) and improve() continues until the plan is
  // feasible (true), a limit is reached, or `until_seconds` after construction.
  bool start(std::vector<Path> first_paths);
  bool improve(double until_seconds);
  // Interval search only: see IntervalSearch::use_walls().
  void use_walls(const std::vector<int>* open_from) { interval_search_.use_walls(open_from); }

  const std::vector<Path>& paths() const { return paths_; }
  // The users of every overloaded resource.
  std::vector<std::vector<int>> clashing_groups() const;
  // Whether every train has a path (always, unless a search failed or time ran out early).
  bool complete() const;
  const PriceTable& prices() const { return table_; }
  int rounds() const { return rounds_; }
  int searches() const { return searches_; }
  int perturbations() const { return perturbations_; }
  long long expansions() const {
    return search_.expansions() + interval_search_.expansions();
  }
  int overloads_at_start() const { return overloads_at_start_; }
  double start_seconds() const { return start_seconds_; }
  double elapsed() const;

 private:
  using Clock = std::chrono::steady_clock;

  bool make_first_plan(std::vector<Path> first_paths);
  std::vector<int> users_of(const Resource& resource) const;
  void remove(const std::vector<int>& trains);
  // Replans the (removed) trains in random order; `cause` is the resource being priced.
  bool replan(std::vector<int> trains, const Resource* cause);
  void raise_price(const Resource& resource, const std::vector<int>& users);
  void check_stagnation();
  Path find_path(const PricedTrain& train, const std::vector<Cost>* heuristic = nullptr);
  // Raises the price of the single-track section behind a clash; false when there is none.
  bool raise_section(const Resource& resource, const std::vector<int>& users);
  bool perturb();
  bool out_of_time() const;

  std::vector<PricedTrain> trains_;
  bool stay_at_target_;
  PricingRequest request_;
  Random& random_;
  PriceTable table_;
  PricedSearch search_;
  IntervalSearch interval_search_;
  HardTargets hard_targets_;
  std::unique_ptr<SectionPrices> sections_;  // null: the paper's prices only
  std::vector<Path> paths_;
  Cost increment_;  // c_delta, grows with every perturbation

  Clock::time_point clock_start_;
  int best_overload_ = 0;  // fewest overloads since the last perturbation
  int stalled_rounds_ = 0;
  int rounds_ = 0;
  int searches_ = 0;
  int perturbations_ = 0;
  int overloads_at_start_ = 0;
  double start_seconds_ = 0.0;
  bool failed_ = false;
};

}  // namespace rail_recovery
