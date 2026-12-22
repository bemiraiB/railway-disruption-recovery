// rail_sections.cpp
//
// Purpose:
//   Split a rail network into single-track sections.
//
// Inputs:
//   The rail graph.
//
// Outputs:
//   Section, position and direction of every state.
//
// Example:
//   RailSections sections(graph);

#include "rail_recovery/pricing/rail_sections.hpp"

namespace rail_recovery {
namespace {

// Plain track: two neighbours, and every heading in use leads to exactly one of them, on
// the far side (no reversing).
bool is_plain_track(const RailGraph& graph, int cell) {
  if (graph.cell_neighbours(cell).size() != 2) return false;
  int used = 0;
  for (int heading = 0; heading < kNumHeadings; ++heading) {
    const std::vector<int>& next = graph.successors(encode_state(cell, heading));
    if (next.empty()) continue;
    if (next.size() > 1) return false;
    if (graph.neighbour(cell, (heading + 2) % kNumHeadings) == state_cell(next[0])) return false;
    ++used;
  }
  return used > 0;
}

}  // namespace

RailSections::RailSections(const RailGraph& graph)
    : places_(static_cast<std::size_t>(graph.num_states())) {
  const int num_cells = graph.num_cells();
  std::vector<char> plain(static_cast<std::size_t>(num_cells), 0);
  std::vector<char> done(static_cast<std::size_t>(num_cells), 0);
  for (int cell = 0; cell < num_cells; ++cell) {
    plain[static_cast<std::size_t>(cell)] = is_plain_track(graph, cell) ? 1 : 0;
  }
  // The neighbour of `cell` that is not `previous`.
  const auto onward = [&](int cell, int previous) {
    const std::vector<int>& ends = graph.cell_neighbours(cell);
    return ends[0] == previous ? ends[1] : ends[0];
  };
  for (int seed = 0; seed < num_cells; ++seed) {
    if (!plain[static_cast<std::size_t>(seed)] || done[static_cast<std::size_t>(seed)]) continue;
    // Walk back to one end of the run, then forward along it.
    int previous = graph.cell_neighbours(seed)[0];
    int first = seed;
    while (plain[static_cast<std::size_t>(previous)] && previous != seed) {
      const int next = onward(previous, first);
      first = previous;
      previous = next;
    }
    std::vector<int> cells;
    const int before = previous;  // the cell just outside position 0
    int cell = first;
    int from = before;
    while (plain[static_cast<std::size_t>(cell)] && !done[static_cast<std::size_t>(cell)]) {
      done[static_cast<std::size_t>(cell)] = 1;
      cells.push_back(cell);
      const int next = onward(cell, from);
      from = cell;
      cell = next;
    }
    const int after = cell;  // the cell just outside the last position
    if (cells.size() < 2 || plain[static_cast<std::size_t>(after)]) continue;  // short or a ring
    const int section = count();
    lengths_.push_back(static_cast<int>(cells.size()));
    for (std::size_t k = 0; k < cells.size(); ++k) {
      const int ahead = k + 1 < cells.size() ? cells[k + 1] : after;
      for (int heading = 0; heading < kNumHeadings; ++heading) {
        const int state = encode_state(cells[k], heading);
        const std::vector<int>& next = graph.successors(state);
        if (next.empty()) continue;
        places_[static_cast<std::size_t>(state)] = {section, static_cast<int>(k),
                                                    state_cell(next[0]) == ahead ? 0 : 1};
      }
    }
  }
}

}  // namespace rail_recovery
