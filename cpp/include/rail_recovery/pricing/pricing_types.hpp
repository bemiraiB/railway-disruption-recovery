// Plain data types of adaptive resource pricing (MAPF-ARP) for trains.
//
// Adaptive Resource Pricing is the method of Wang, Su, Luo, Gao and Lu,
// "Adaptive Resource Pricing for Multi-Agent Path Finding via Space-Time
// Resource Competition" (arXiv 2612.01756, AAAI 2027). Default values are the
// ones in the paper's Table 1.
//
// Purpose:
//   Define the request, the result and the value types that the price table,
//   the priced search and the pricing loop share.
//
// Inputs:
//   None (header of plain structs and enums).
//
// Outputs:
//   Types used by PriceTable, PricedSearch, ResourcePricing and LnsSession.
//
// Example:
//   PricingRequest request;
//   request.start = PricingStart::kTimetable;
//   request.max_seconds = 10.0;

#pragma once

#include <cstdint>
#include <limits>
#include <vector>

#include "rail_recovery/types.hpp"

namespace rail_recovery {

// Costs are fixed-point numbers: kCostUnit is one time step. Integers make sums exact, so
// adding and removing the same price always cancels out.
using Cost = std::int64_t;
constexpr Cost kCostUnit = 1000000;
constexpr Cost kInfiniteCost = std::numeric_limits<Cost>::max() / 4;
constexpr Cost kMaxPrice = kCostUnit * 1000000000LL;  // prices are capped here (never reached)

// The shared resources of the paper: a cell at one time, a track link between two cells at
// one time, and a target cell from its owner's arrival onward (robots that stay only).
enum class ResourceType : int { kVertex = 0, kEdge = 1, kTarget = 2 };

// One resource: `id` is a cell (vertex, target) or an edge id; `time` is unused for targets.
struct Resource {
  ResourceType type = ResourceType::kVertex;
  int id = -1;
  int time = 0;
};

// How the first, possibly clashing, plan is made.
enum class PricingStart : int {
  kScratch = 0,    // the paper: plan every agent from its start, one after the other
  kTimetable = 1,  // ours: keep every train's running timetable, late trains shifted
};

// When the search counts as stuck.
enum class StagnationRule : int {
  // The authors' program: `stagnation_rounds` without a new best AND the overload has grown
  // by at least max(10, 20%) over the best, or three times as many rounds.
  kReferenceProgram = 0,
  kPaper = 1,  // the paper's text: `stagnation_rounds` without a new best
};

// How the cheapest route is searched. Both find a path of the same, lowest cost.
enum class SearchKind : int {
  kTimeStep = 0,  // the paper's space-time A*
  kInterval = 1,  // ours: one node per price-free waiting interval; much faster
};

struct PricingRequest {
  SearchKind search = SearchKind::kInterval;
  PricingStart start = PricingStart::kScratch;
  StagnationRule stagnation_rule = StagnationRule::kReferenceProgram;
  double base_price = 1.0;             // c_b
  double price_increment = 1.0;        // c_delta
  int stagnation_rounds = 30;          // tau; <= 0 turns the perturbation off
  double perturbation_scale = 1.4;     // alpha
  double replan_share = 0.3;           // rho
  double hard_target_threshold = 10.0;  // theta_t; < 0 turns hard targets off
  int beam_width = 50;                 // owner of a hard target; <= 0 turns the mode off
  // Our own addition, not in the paper: also price whole single-track sections.
  bool section_prices = false;
  double section_base_price = 1.0;
  double hard_section_threshold = 10.0;
  // Our own addition: spend up to this long (part of max_seconds) on planning the trains that
  // still clash around the others when the prices have not solved every clash. 0: off.
  double repair_seconds = 0.0;
  double max_seconds = std::numeric_limits<double>::infinity();
  int max_rounds = -1;  // < 0: no limit
};

struct PricingResult {
  bool feasible = false;  // the plan has no clash
  bool repaired = false;  // ... because the last clashes were repaired
  bool adopted = false;   // the plan was better than the session's plan and replaced it
  int rounds = 0;
  int searches = 0;
  long long expansions = 0;
  int perturbations = 0;
  int overloads_at_start = 0;  // after the first plan
  int overloads_at_end = 0;
  long long delay_before = 0;  // the session's plan
  long long delay_found = -1;  // the priced plan, when feasible
  long long delay_after = 0;   // the session's plan afterwards
  double start_seconds = 0.0;  // time to make the first plan
  double seconds = 0.0;
};

// What the priced search needs to know about one train (or robot).
struct PricedTrain {
  int index = 0;  // position in the list of trains
  bool off_map = false;
  int start_state = -1;
  int start_time = 0;
  int earliest_move_time = 0;
  int target_cell = -1;
  const std::vector<int>* distances = nullptr;  // RailGraph::distances_to(target_cell)
};

}  // namespace rail_recovery
