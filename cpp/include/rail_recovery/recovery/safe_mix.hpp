// Safe-mix: a repair that always ends with a valid plan.
//
// After a breakdown there are two plans. The late timetable keeps every train's own route and
// times as far as possible, but trains clash. The safe plan (delay propagation) never clashes,
// but one late train holds up everybody behind it. Safe-mix combines them train by train:
//
//   1. Start from the late timetable and take out enough trains to remove all clashes.
//   2. Put them back one at a time on the fastest route that clashes with nobody.
//   3. A train that finds no such route may push others out of its way a few times; then it
//      takes its safe path for good. MixBoard does steps 2 and 3 and explains why they
//      always end. In the worst case the result is the safe plan itself.
//
// Purpose:
//   Declare the repair.
//
// Inputs:
//   The rail graph, the trains, a clash-free safe plan, optional breakdown walls, limits,
//   and a wish plan that may clash.
//
// Outputs:
//   A clash-free plan, or nothing when the time ran out first.
//
// Example:
//   SafeMix mix(graph, trains, safe_plan, walls, options);  // MixOptions
//   std::optional<std::vector<Path>> plan = mix.run(late_timetable, random, 0.5);

#pragma once

#include <optional>
#include <vector>

#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/random.hpp"
#include "rail_recovery/recovery/mix_board.hpp"

namespace rail_recovery {

class SafeMix {
 public:
  // `walls` may be null. All references must outlive the object.
  SafeMix(const RailGraph& graph, const std::vector<PricedTrain>& trains,
          const std::vector<Path>& safe_plan, const std::vector<int>* walls,
          const MixOptions& options);

  // One mix. An empty path in `wish` marks a train that has no wish and is always planned.
  std::optional<std::vector<Path>> run(std::vector<Path> wish, Random& random,
                                       double max_seconds);

  // What the last run() did.
  int safe_paths() const { return safe_paths_; }
  int pushes() const { return pushes_; }
  int searches() const { return searches_; }
  int clashing_pairs() const { return clashing_pairs_; }

 private:
  const RailGraph& graph_;
  const std::vector<PricedTrain>& trains_;
  const std::vector<Path>& safe_plan_;
  const std::vector<int>* walls_;
  MixOptions options_;
  int safe_paths_ = 0;
  int pushes_ = 0;
  int searches_ = 0;
  int clashing_pairs_ = 0;
};

// Trains to take out so that no two of the others clash: always the one that clashes with
// most others, and trains on the map only when no other choice is left. `clashes` lists for
// every train the trains it clashes with.
std::vector<int> trains_to_take_out(const std::vector<std::vector<int>>& clashes,
                                    const std::vector<PricedTrain>& trains);

}  // namespace rail_recovery
