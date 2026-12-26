// Which trains stand on a cell at a time step, for plans that may still clash.
//
// Purpose:
//   Answer "which trains does this path run into?" in time proportional to
//   the path. ReservationTable holds one train per cell and rejects clashes;
//   PriceTable counts users but does not name them. This index names them.
//
// Inputs:
//   Paths to insert and erase, with the train's index.
//
// Outputs:
//   The trains that share a cell with a path, or swap cells with it.
//
// Example:
//   Occupancy occupancy(graph.num_cells(), current_time);
//   occupancy.insert(3, path);
//   std::vector<int> met = occupancy.clashes(other_path, /*train=*/4);

#pragma once

#include <cstdint>
#include <unordered_map>
#include <vector>

#include "rail_recovery/types.hpp"

namespace rail_recovery {

class Occupancy {
 public:
  Occupancy(int num_cells, int first_time);

  void insert(int train, const Path& path);
  void erase(int train, const Path& path);

  // Trains on `cell` at `time`, added to `out` (duplicates possible).
  void trains_on(int cell, int time, std::vector<int>& out) const;
  // Trains other than `train` that clash with `path`; sorted, each once.
  std::vector<int> clashes(const Path& path, int train) const;
  // Trains other than `train` that a step from `from` at time - 1 to `to` at `time` runs
  // into, added to `out`. `from` is -1 when the train enters the map.
  void step_clashes(int from, int to, int time, int train, std::vector<int>& out) const;
  // Last time anybody was planned on `cell` so far, or first_time - 1.
  int last_time(int cell) const {
    return first_time_ + static_cast<int>(cells_[static_cast<std::size_t>(cell)].size()) - 1;
  }

 private:
  static constexpr int kNobody = -1;
  static std::uint64_t key(int cell, int time) {
    return (static_cast<std::uint64_t>(cell) << 32) | static_cast<std::uint32_t>(time);
  }

  int first_time_;
  std::vector<std::vector<int>> cells_;  // the first train on a cell, by time
  std::unordered_map<std::uint64_t, std::vector<int>> others_;  // further trains, when clashing
};

}  // namespace rail_recovery
