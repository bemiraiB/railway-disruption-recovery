// Parallel Push and Swap (PPS): a fast, rule-based first plan for classic MAPF.
//
// Purpose:
//   Find a conflict-free (usually long) plan for agents on an open grid by
//   pushing agents along shortest paths and swapping pairs whose paths depend
//   on each other (Sajid, Luna and Bekris, 2012). MAPF-LNS uses it as the first
//   plan on its most crowded benchmark rows. Adapted from Keisuke Okumura's
//   MIT-licensed implementation (see THIRD_PARTY_NOTICES.md).
//
// Inputs:
//   A heading-free rail graph (a 4-connected grid), the start and goal cell of
//   every agent (in priority order), and a time limit in seconds.
//
// Outputs:
//   One cell sequence per agent, one cell per time step from time 0 to the
//   agent's last arrival at its goal, or std::nullopt when PPS gives up or runs
//   out of time.
//
// Example:
//   std::optional<std::vector<std::vector<int>>> plan =
//       push_and_swap(graph, {0, 5}, {5, 0}, /*max_seconds=*/10.0);

#pragma once

#include <optional>
#include <vector>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

std::optional<std::vector<std::vector<int>>> push_and_swap(const RailGraph& graph,
                                                           const std::vector<int>& start_cells,
                                                           const std::vector<int>& goal_cells,
                                                           double max_seconds);

}  // namespace rail_recovery
