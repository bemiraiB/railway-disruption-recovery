// Prices for whole single-track sections (our addition to MAPF-ARP for railways).
//
// A price on one cell at one time cannot solve a head-on meeting on single
// track: when one train waits a step, the meeting only moves to the next cell.
// Every cell and time of the section would have to become dear, one by one.
// This table prices the real shared resource instead: the section, which can
// carry trains in one direction at a time. Like the paper's target price it
// has no time index, because a head-on meeting is impossible at any time. A
// train pays it once for every opposing train it would meet in the section.
//
// Trains that end their trip inside the section are left to the cell prices:
// they may leave the map before the meeting.
//
// Purpose:
//   Track who runs through each section in which direction, and price meetings.
//
// Inputs:
//   The rail sections, paths by train, and price changes.
//
// Outputs:
//   The extra cost of a move, and the section behind a clash.
//
// Example:
//   SectionPrices prices(graph, kCostUnit, 10.0);
//   prices.insert(train, path);
//   Cost extra = prices.meeting_cost(from_state, to_state, time, target_cell);

#pragma once

#include <vector>

#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/pricing/rail_sections.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class SectionPrices {
 public:
  SectionPrices(const RailGraph& graph, const std::vector<PricedTrain>& trains, Cost base_price,
                double hard_threshold);

  void insert(int train, const Path& path);
  void erase(int train);

  // Price of the meetings that start when a train is in `to` at `time` after `from` (-1: off
  // the map) at time - 1: with every opposing train inside when it enters the section, and
  // with every opposing train that enters while it is inside.
  Cost meeting_cost(int train, int from, int to, int time) const;

  // First time after `time` at which an opposing train enters the section of a train that
  // waits in `state` and runs towards it; INT_MAX when none does.
  int next_meeting(int train, int state, int time) const;

  // The section in which `a` and `b` meet head-on at `time`, or -1.
  int meeting_section(int a, int b, int time) const;

  // Raises the price of `section` after trains `a` and `b` met in it. Past the threshold it
  // jumps to the longer of the two stays in the section, the wait that avoids the meeting.
  void raise(int section, int a, int b, Cost amount);
  void scale(double factor);

 private:
  struct Visit {  // one train's stay in one section
    int train = -1;
    int section = -1;
    int direction = 0;
    int enter = 0;                // first time in the section
    std::vector<int> positions;  // by time, from `enter`

    int leave() const { return enter + static_cast<int>(positions.size()) - 1; }
    int position(int time) const { return positions[static_cast<std::size_t>(time - enter)]; }
  };
  struct Track {  // one direction of one section
    std::vector<Visit> visits;  // trains that run through, not those that end inside
  };

  static bool facing(int direction, int position, int other) {
    return direction == 0 ? position <= other : position >= other;
  }
  Track& track(int section, int direction) {
    return tracks_[static_cast<std::size_t>(section) * 2 + static_cast<std::size_t>(direction)];
  }
  const Track& track(int section, int direction) const {
    return tracks_[static_cast<std::size_t>(section) * 2 + static_cast<std::size_t>(direction)];
  }
  const Visit* visit_of(int train, int section, int time) const;
  bool ends_ahead(int train, const RailSections::Place& place) const;

  RailSections sections_;
  Cost base_;
  Cost threshold_;
  std::vector<Cost> price_;       // by section, on top of the base price
  std::vector<Track> tracks_;     // two per section
  std::vector<RailSections::Place> target_place_;  // by train: section and position
  std::vector<std::vector<int>> visited_;  // by train: track indices to clean up
};

}  // namespace rail_recovery
