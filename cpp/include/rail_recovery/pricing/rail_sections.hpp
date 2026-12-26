// Single-track sections of a rail network: runs of plain track between switches.
//
// Purpose:
//   Find every maximal run of cells with exactly two connected neighbours and
//   no choice of route. Two trains that meet head-on inside one can never
//   pass each other. Give each (cell, heading) state its section, its
//   position along it and its running direction.
//
// Inputs:
//   The rail graph.
//
// Outputs:
//   A Place per state; section -1 on switches, crossings and dead ends.
//
// Example:
//   RailSections sections(graph);
//   const RailSections::Place& place = sections.at(state);

#pragma once

#include <vector>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class RailSections {
 public:
  struct Place {
    int section = -1;
    int position = 0;   // index of the cell along the section
    int direction = 0;  // 0: towards higher positions, 1: towards lower ones
  };

  explicit RailSections(const RailGraph& graph);

  const Place& at(int state) const { return places_[static_cast<std::size_t>(state)]; }
  int count() const { return static_cast<int>(lengths_.size()); }
  int length(int section) const { return lengths_[static_cast<std::size_t>(section)]; }

 private:
  std::vector<Place> places_;  // by state
  std::vector<int> lengths_;   // by section, in cells
};

}  // namespace rail_recovery
