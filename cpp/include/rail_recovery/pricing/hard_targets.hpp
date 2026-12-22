// Hard target resources (Section 4.3 of the MAPF-ARP paper), for agents that stay.
//
// An agent that parks on another agent's only route causes a clash that small
// price steps resolve slowly. Once a target's price passes a threshold it is
// "hard": its price jumps to the largest difference in route length between
// the agents involved, the target's owner is replanned with a beam search, and
// the others get a cost-to-go that already includes the price of passing hard
// targets after their owners have arrived.
//
// Purpose:
//   Decide which targets are hard, set their price and build that cost-to-go.
//
// Inputs:
//   The rail graph (an open grid, where headings do not matter), the trains
//   and the price table.
//
// Outputs:
//   Hard flags, raised target prices and per-cell heuristics.
//
// Example:
//   hard_targets.after_raise(cell, users, table);
//   if (hard_targets.is_hard(cell)) use_heuristic(hard_targets.heuristic(i, cell, table));

#pragma once

#include <vector>

#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class HardTargets {
 public:
  // `enabled` is false for trains, which leave the map at their targets.
  HardTargets(const RailGraph& graph, const std::vector<PricedTrain>& trains, double threshold,
              bool enabled);

  int owner(int cell) const { return owner_[static_cast<std::size_t>(cell)]; }
  bool is_hard(int cell) const { return enabled_ && hard_[static_cast<std::size_t>(cell)] != 0; }

  // Called after the price of target `cell` went up; `users` are the agents that clash on it.
  void after_raise(int cell, const std::vector<int>& users, PriceTable& table);
  // An agent's path changed: remember its arrival; losing a path makes its target soft again.
  void path_set(int agent, int arrival_time);
  void path_removed(int agent);

  // Cost-to-go by cell for `agent` when it has to get past the hard target `cell`. Kept per
  // agent until another target asks for it, as in the authors' program.
  const std::vector<Cost>& heuristic(int agent, int cell, const PriceTable& table);

 private:
  struct CachedHeuristic {
    int cell = -1;
    std::vector<Cost> values;
  };

  Cost route_length(int agent) const;
  void compute_heuristic(int agent, const PriceTable& table, std::vector<Cost>& values) const;

  const RailGraph& graph_;
  const std::vector<PricedTrain>& trains_;
  double threshold_;
  bool enabled_;
  std::vector<int> owner_;  // by cell: the agent whose target it is, or -1
  std::vector<char> hard_;  // by cell
  std::vector<int> arrival_;                 // by agent: last known arrival time
  std::vector<std::vector<int>> from_start_;  // by agent: steps from its start to every cell
  std::vector<CachedHeuristic> cache_;       // by agent
};

}  // namespace rail_recovery
