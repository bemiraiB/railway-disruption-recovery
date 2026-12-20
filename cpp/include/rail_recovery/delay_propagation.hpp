// Delay propagation: the fast, always-feasible first repair after a disruption.
//
// Every train keeps its previous route, and the order in which trains pass
// through each cell is kept as well (the minimum communication policy of
// Ma, Kumar and Koenig, AAAI 2017, also used by the 2020 Flatland Challenge
// winners). A train enters its next cell only when it is that cell's next
// visitor, the cell is free or is being vacated in the same step (trains
// rotating around a loop move together, as Flatland allows), and the previous
// plan did not have it there any earlier. Because the previous plan
// was conflict-free, the result is conflict-free and deadlock-free; it only
// adds delay.
//
// Purpose:
//   Declare delay propagation, the always-feasible first repair after a disruption.
//
// Inputs:
//   The rail graph, agents with reference paths, the current time and a time guard.
//
// Outputs:
//   One Path per agent, or std::nullopt with an error.
//
// Example:
//   auto paths = propagate_delays(graph, agents, now, max_time, &error);

#pragma once

#include <optional>
#include <string>
#include <vector>

#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/types.hpp"

namespace rail_recovery {

// Returns one path per agent (empty for done agents), or std::nullopt with
// `error` set when the input is inconsistent or no progress is possible
// before `max_time`.
std::optional<std::vector<Path>> propagate_delays(const RailGraph& graph,
                                                  const std::vector<AgentSpec>& agents,
                                                  int current_time, int max_time,
                                                  std::string* error);

}  // namespace rail_recovery
