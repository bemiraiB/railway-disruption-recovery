// rail_graph.cpp
//
// Purpose:
//   Implement RailGraph: decode Flatland bitmasks into successor lists and run backward
//   breadth-first search for distances.
//
// Inputs:
//   Grid size and transition bitmasks (see rail_graph.hpp).
//
// Outputs:
//   The successor table and distance vectors.
//
// Example:
//   RailGraph graph(height, width, masks);
//   int h = graph.distances_to(target)[state];

#include "rail_recovery/rail_graph.hpp"

#include <algorithm>
#include <deque>
#include <stdexcept>
#include <utility>

namespace rail_recovery {

RailGraph::RailGraph(int height, int width, std::vector<std::uint8_t> transitions)
    : height_(height), width_(width) {
  if (height <= 0 || width <= 0) {
    throw std::invalid_argument("RailGraph: height and width must be positive");
  }
  if (transitions.size() != static_cast<std::size_t>(num_states())) {
    throw std::invalid_argument("RailGraph: expected height * width * 4 transition masks");
  }
  successors_.assign(num_states(), {});
  predecessors_.assign(num_states(), {});
  cell_neighbours_.assign(num_cells(), {});
  for (int cell = 0; cell < num_cells(); ++cell) {
    for (int heading = 1; heading < kNumHeadings; ++heading) {
      if (transitions[encode_state(cell, heading)] != transitions[encode_state(cell, 0)]) {
        heading_free_ = false;
      }
    }
    for (int heading = 0; heading < kNumHeadings; ++heading) {
      const int state = encode_state(cell, heading);
      const std::uint8_t mask = transitions[state];
      for (int next_heading = 0; next_heading < kNumHeadings; ++next_heading) {
        if ((mask & (1u << next_heading)) == 0) continue;
        const int next_cell = neighbour(cell, next_heading);
        if (next_cell < 0) continue;
        const int next_state = encode_state(next_cell, next_heading);
        successors_[state].push_back(next_state);
        predecessors_[next_state].push_back(state);
        cell_neighbours_[cell].push_back(next_cell);
        cell_neighbours_[next_cell].push_back(cell);
      }
    }
  }
  for (std::vector<int>& cells : cell_neighbours_) {
    std::sort(cells.begin(), cells.end());
    cells.erase(std::unique(cells.begin(), cells.end()), cells.end());
  }
}

int RailGraph::neighbour(int cell, int heading) const {
  const int row = cell / width_;
  const int col = cell % width_;
  int next_row = row;
  int next_col = col;
  switch (heading) {
    case kNorth:
      --next_row;
      break;
    case kEast:
      ++next_col;
      break;
    case kSouth:
      ++next_row;
      break;
    case kWest:
      --next_col;
      break;
    default:
      return -1;
  }
  if (next_row < 0 || next_row >= height_ || next_col < 0 || next_col >= width_) return -1;
  return next_row * width_ + next_col;
}

std::vector<int> RailGraph::distances_to(int target_cell) const {
  if (target_cell < 0 || target_cell >= num_cells()) {
    throw std::out_of_range("RailGraph::distances_to: target cell outside the grid");
  }
  std::vector<int> distance(num_states(), kUnreachable);
  std::deque<int> frontier;
  for (int heading = 0; heading < kNumHeadings; ++heading) {
    const int state = encode_state(target_cell, heading);
    distance[state] = 0;
    frontier.push_back(state);
  }
  while (!frontier.empty()) {
    const int state = frontier.front();
    frontier.pop_front();
    for (const int previous : predecessors_[state]) {
      if (distance[previous] != kUnreachable) continue;
      distance[previous] = distance[state] + 1;
      frontier.push_back(previous);
    }
  }
  return distance;
}

}  // namespace rail_recovery
