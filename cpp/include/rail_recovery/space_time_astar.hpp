// Single-train planner: A* over (state, time) that avoids the reserved trajectories
// of all other trains.
//
// Purpose:
//   Declare the single-train space-time A* search and its request type.
//
// Inputs:
//   A SearchRequest.
//
// Outputs:
//   The earliest-arrival Path, or std::nullopt.
//
// Example:
//   SearchRequest request;
//   request.target_cell = 5;
//   auto path = find_path(graph, reservations, request);

#pragma once

#include <cstdint>
#include <optional>
#include <vector>

#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/reservation_table.hpp"
#include "rail_recovery/types.hpp"

namespace rail_recovery {

struct SearchRequest {
  int agent = 0;
  bool off_map = false;         // true: start off the map and enter at start_state
  int start_state = -1;         // current state (on map) or entry state (off map)
  int start_time = 0;
  int earliest_move_time = 0;   // first time the train may occupy a new state
  int target_cell = -1;
  int horizon = 0;              // latest time step the search considers
  const std::vector<int>* distances = nullptr;  // RailGraph::distances_to(target_cell)
  int max_expansions = 2000000;
  // Among equally good nodes, pick at random (as MAPF-LNS does) instead of by creation
  // order. `tie_seed` makes the choice reproducible.
  bool random_ties = false;
  std::uint64_t tie_seed = 0;
};

// Returns the earliest-arrival path, or std::nullopt when the target cannot be
// reached by `horizon` (or the expansion limit is hit).
std::optional<Path> find_path(const RailGraph& graph, const ReservationTable& reservations,
                              const SearchRequest& request);

}  // namespace rail_recovery
