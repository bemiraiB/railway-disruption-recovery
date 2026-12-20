// Space-time occupancy of the planned trains.
//
// Flatland forbids two trains in one cell at the same time and two trains
// swapping cells in one step. A train may enter a cell that another train
// leaves in the same step, so following is allowed.
//
// Purpose:
//   Track which train occupies each cell at each time, so single-train searches avoid
//   conflicts.
//
// Inputs:
//   Train indices and their Paths.
//
// Outputs:
//   Occupancy and conflict queries.
//
// Example:
//   ReservationTable table(num_cells);
//   table.add_path(0, path);
//   bool ok = table.is_move_free(from, to, time, /*agent=*/1);

#pragma once

#include <cstdint>
#include <unordered_map>

#include "rail_recovery/types.hpp"

namespace rail_recovery {

class ReservationTable {
 public:
  explicit ReservationTable(int num_cells) : num_cells_(num_cells) {}

  void add_path(int agent, const Path& path);
  void remove_path(int agent, const Path& path);

  // Train occupying `cell` at `time`, or -1.
  int occupant(int cell, int time) const;

  // True when `agent` may occupy `cell` at `time`.
  bool is_cell_free(int cell, int time, int agent) const;

  // True when `agent` may move from `from_cell` at `time` to `to_cell` at time + 1.
  bool is_move_free(int from_cell, int to_cell, int time, int agent) const;

 private:
  std::int64_t key(int cell, int time) const {
    return static_cast<std::int64_t>(time) * num_cells_ + cell;
  }

  int num_cells_;
  std::unordered_map<std::int64_t, int> occupancy_;
};

}  // namespace rail_recovery
