// The recursive pushing of PUSH, adapted to one repair of a train timetable. A rival of safe-mix.
//
// PUSH (Sanjay and Li, "Scalable Long-Horizon Planning with Staggered Updates for Lifelong
// MAPF", arXiv 2608.06702) is made for robots that keep getting new goals. It plans windows of W
// steps, replans a few robots per time step and counts goals reached. Trains here have one target
// and lateness counts, so windows, staggering and tasks are gone. What stays is the repair itself:
//
//   PushPlan: a train gets the earliest route that runs into at most ONE unprotected train. That
//   train is planned again by the same rule, with everybody up the chain protected. If it finds
//   no route it keeps its old one, and the train before looks for a route without this clash. So
//   a failed push is taken back as a whole.
//   Anytime loop: PushPlan for one train after the other; the result is kept when the trains do
//   not arrive later in total.
//
// Safe-mix differs in three points: a train may push several trains at once; when a train finds no
// route only this train goes back to its safe path, not the whole chain; and it can start from
// a plan with clashes.
//
// Purpose:
//   Declare the rival.
//
// Inputs:
//   The rail graph, the trains, optional walls, a clash-free plan and per train the earliest arrival
//   worth aiming for.
//
// Outputs:
//   A clash-free plan with a sum of arrival times that is no larger.
//
// Example:
//   PushRepair repair(graph, trains, walls, now, horizon, plan, aims, settings);
//   repair.run(random, /*max_seconds=*/5.0);

#pragma once

#include <chrono>
#include <utility>
#include <vector>

#include "rail_recovery/random.hpp"
#include "rail_recovery/recovery/push_search.hpp"
#include "rail_recovery/recovery/recovery_types.hpp"

namespace rail_recovery {

class PushRepair {
 public:
  PushRepair(const RailGraph& graph, const std::vector<PricedTrain>& trains,
             const std::vector<int>* walls, int current_time, int horizon, std::vector<Path> plan,
             std::vector<int> aims, const PushSettings& settings);

  void run(Random& random, double max_seconds);

  const std::vector<Path>& plan() const { return plan_; }
  int calls() const { return calls_; }
  int kept() const { return kept_; }
  int pushes() const { return pushes_; }
  int searches() const { return searches_; }

 private:
  using Clock = std::chrono::steady_clock;

  void call(int train, Clock::time_point until);
  // Plans `train`, which is off the grid, and whoever is in its way. `slack` is by how much the
  // trains may still arrive later in total. False: nothing has changed.
  bool push_plan(int train, bool first, long long& slack, Clock::time_point until);
  PushBan ban_for(const PushRoute& route) const;
  int lateness(std::size_t i) const { return std::max(0, plan_[i].arrival_time() - aims_[i]); }
  int draw(Random& random) const;

  const std::vector<PricedTrain>& trains_;
  PushSettings settings_;
  PushSearch search_;
  std::vector<Path> plan_;
  std::vector<int> aims_;
  std::vector<char> protected_;
  std::vector<int> visits_;
  std::vector<std::pair<int, Path>> undo_;
  int calls_ = 0;
  int kept_ = 0;
  int pushes_ = 0;
  int searches_ = 0;
};

}  // namespace rail_recovery
