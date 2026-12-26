// Space-time occupancy of the planned trains.
//
// Flatland forbids two trains in one cell at the same time and two trains
// swapping cells in one step. A train may enter a cell that another train
// leaves in the same step, so following is allowed.
//
// In "stay at target" mode (classic MAPF, used for the MovingAI parity check)
// an agent does not leave the map at its target: it keeps the target cell
// from its arrival time onward.
//
// Purpose:
//   Track which train occupies each cell at each time, so single-train searches avoid
//   conflicts, and answer the per-cell questions the MAPF-LNS neighbourhood rules ask.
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
#include <map>
#include <vector>

#include "rail_recovery/types.hpp"

namespace rail_recovery {

class PriceTable;

class ReservationTable {
 public:
  explicit ReservationTable(int num_cells, bool stay_at_target = false);

  void add_path(int agent, const Path& path);
  void remove_path(int agent, const Path& path);

  // While set, every path added or removed here is also added to or removed from `mirror`.
  void set_mirror(PriceTable* mirror) { mirror_ = mirror; }

  // Agent occupying `cell` at `time` (a moving path or, in stay mode, an agent that has
  // finished there), or -1.
  int occupant(int cell, int time) const;

  // Like occupant(), but ignores agents that have finished (moving paths only).
  int path_occupant(int cell, int time) const;

  // Last time a moving path occupies `cell`, or -1 when none does.
  int last_path_time(int cell) const;

  // True when `agent` may occupy `cell` at `time`.
  bool is_cell_free(int cell, int time, int agent) const;

  // True when `agent` may move from `from_cell` at `time` to `to_cell` at time + 1.
  bool is_move_free(int from_cell, int to_cell, int time, int agent) const;

  bool stay_at_target() const { return stay_at_target_; }

  // Last time any stored path moves (its arrival), or -1 when the table is empty. After
  // it, the occupancy never changes.
  int makespan() const { return arrivals_.empty() ? -1 : arrivals_.rbegin()->first; }

 private:
  static constexpr int kNoAgent = -1;
  static constexpr int kNever = 2147483647;

  // cells_[cell][time] is the agent on `cell` at `time`, or kNoAgent. Indexed by absolute time.
  std::vector<std::vector<int>> cells_;
  std::vector<int> goal_time_;   // stay mode: arrival time of the agent finished at the cell
  std::vector<int> goal_agent_;  // stay mode: that agent
  std::map<int, int> arrivals_;  // arrival time -> number of stored paths arriving then
  bool stay_at_target_;
  PriceTable* mirror_ = nullptr;
};

}  // namespace rail_recovery
