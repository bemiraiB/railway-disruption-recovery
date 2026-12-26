// Directed rail network of a Flatland grid.
//
// A train's state is the cell it occupies together with its heading. Flatland
// encodes, for every cell and incoming heading, the set of headings a train may
// leave with. A move in heading `d` always enters the neighbouring cell in that
// direction and leaves the train facing `d`.
//
// Purpose:
//   Build the directed (cell, heading) graph of a Flatland grid and compute exact distances to
//   a target cell, used as the A* heuristic.
//
// Inputs:
//   Grid height and width and height * width * 4 transition bitmasks.
//
// Outputs:
//   Successor states and backward breadth-first distances (kUnreachable where no path exists).
//
// Example:
//   RailGraph graph(1, 6, masks);
//   std::vector<int> d = graph.distances_to(/*target_cell=*/5);

#pragma once

#include <cstdint>
#include <vector>

namespace rail_recovery {

// Flatland's Grid4 directions.
enum Heading : int { kNorth = 0, kEast = 1, kSouth = 2, kWest = 3 };

constexpr int kNumHeadings = 4;
constexpr int kUnreachable = -1;

// Encodes a (cell, heading) pair as a single integer.
inline int encode_state(int cell, int heading) { return cell * kNumHeadings + heading; }
inline int state_cell(int state) { return state / kNumHeadings; }
inline int state_heading(int state) { return state % kNumHeadings; }

class RailGraph {
 public:
  // `transitions` holds height * width * 4 bitmasks. Entry encode_state(cell, h)
  // has bit `d` set when a train in `cell` facing `h` may move in heading `d`.
  RailGraph(int height, int width, std::vector<std::uint8_t> transitions);

  int height() const { return height_; }
  int width() const { return width_; }
  int num_cells() const { return height_ * width_; }
  int num_states() const { return num_cells() * kNumHeadings; }

  // Cell reached by leaving `cell` in `heading`, or -1 when that leaves the grid.
  int neighbour(int cell, int heading) const;

  // States reachable from `state` in one move.
  const std::vector<int>& successors(int state) const { return successors_[state]; }

  // Minimum number of moves from every state to any state in `target_cell`,
  // or kUnreachable. Computed with a backward breadth-first search.
  std::vector<int> distances_to(int target_cell) const;

  // Cells joined to `cell` by a track in either direction, in ascending order. Its size is
  // the cell's degree; a cell of degree 3 or more is an intersection (MAPF-LNS map rule).
  const std::vector<int>& cell_neighbours(int cell) const { return cell_neighbours_[cell]; }

  // True when, in every cell, all four headings allow the same moves (an open grid, as in
  // classic MAPF). The heading then never matters and searches can ignore it.
  bool heading_free() const { return heading_free_; }

 private:
  int height_;
  int width_;
  std::vector<std::vector<int>> successors_;
  std::vector<std::vector<int>> predecessors_;
  std::vector<std::vector<int>> cell_neighbours_;
  bool heading_free_ = true;
};

}  // namespace rail_recovery
