// reservation_table.cpp
//
// Purpose:
//   Implement the space-time reservation table: add and remove train paths and answer vertex
//   and swap conflict queries.
//
// Inputs:
//   Train indices and their Paths.
//
// Outputs:
//   Occupancy answers for the single-train search.
//
// Example:
//   ReservationTable table(num_cells);
//   table.add_path(0, path);
//   bool free = table.is_cell_free(cell, time, /*agent=*/1);

#include "rail_recovery/reservation_table.hpp"

#include <stdexcept>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

void ReservationTable::add_path(int agent, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    const auto [it, inserted] = occupancy_.emplace(key(state_cell(path.states[k]), time), agent);
    if (!inserted && it->second != agent) {
      throw std::logic_error("ReservationTable: vertex conflict while adding a path");
    }
  }
}

void ReservationTable::remove_path(int agent, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    const auto it = occupancy_.find(key(state_cell(path.states[k]), time));
    if (it != occupancy_.end() && it->second == agent) occupancy_.erase(it);
  }
}

int ReservationTable::occupant(int cell, int time) const {
  const auto it = occupancy_.find(key(cell, time));
  return it == occupancy_.end() ? -1 : it->second;
}

bool ReservationTable::is_cell_free(int cell, int time, int agent) const {
  const int other = occupant(cell, time);
  return other < 0 || other == agent;
}

bool ReservationTable::is_move_free(int from_cell, int to_cell, int time, int agent) const {
  if (!is_cell_free(to_cell, time + 1, agent)) return false;
  // Swap: the train now in to_cell would be in from_cell one step later.
  const int other = occupant(to_cell, time);
  return other < 0 || other == agent || occupant(from_cell, time + 1) != other;
}

}  // namespace rail_recovery
