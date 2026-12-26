// pricing.hpp: adaptive resource pricing (MAPF-ARP, Wang et al., arXiv 2612.01756)
// on DISPLIB tracks, with the timetable start and the final clash repair.
#pragma once
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"

struct PricingSettings {
  bool timetable_start = true;  // every train at its earliest times, clashes allowed
  double base = 1.0;            // price of one shared second
  double increment = 1.0;       // added per second of the clash in each round ...
  double clash_unit = 60.0;     // ... and at least increment * clash_unit for the whole clash
  int slot_seconds = 30;
  int stagnation_rounds = 30;
  double scale = 1.4;
  double replan_share = 0.3;
};

struct PricingStats {
  bool solved = false;    // every clash was priced away
  bool repaired = false;  // the last clashes were repaired
  long long rounds = 0;
  int perturbations = 0;
  std::size_t clashes_at_start = 0;
  std::size_t clashes_at_end = 0;
};

// Plans all trains; prices until `price_until` seconds on the clock, then repairs until
// `repair_until`. Returns an empty list when there is still a clash.
std::vector<Plan> run_pricing(const Problem& problem, const PricingSettings& settings,
                              const Deadline& clock, double price_until, double repair_until,
                              Random& random, PricingStats& stats);

// Plans the trains one by one in `order` without clashes around those already in `plans`.
// A train that finds no way takes the trains in its way out; they are planned again later.
// False when that has not ended by `until`.
bool plan_in_order(const Problem& problem, const std::vector<int>& order, Random& random,
                   const Deadline& clock, double until, std::vector<Plan>& plans);
