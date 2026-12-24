// Repeated safe-mix: every valid plan is the safe plan of the next, better one.
//
// The guarantee of safe-mix needs a safe plan without clashes, and the plan it made is one.
// So it can be used again and again: give one late train the route it would like, with a small
// price on every clash, take out the trains in its way, and let the board settle them. Whoever
// finds no route falls back to its path in the current plan. The result is always valid; it is
// kept when the trains arrive earlier in total, and otherwise undone.
//
// Purpose:
//   Declare the improvement loop.
//
// Inputs:
//   The rail graph, the trains, optional walls, limits, a clash-free plan, and per train the
//   earliest arrival worth aiming for (its timetable, or later when it cannot make that).
//
// Outputs:
//   A clash-free plan with a sum of arrival times that is no larger.
//
// Example:
//   MixImprover improver(graph, trains, walls, options, plan, aims, 3.0, 100.0);
//   improver.run(random, /*max_seconds=*/2.0);
//   const std::vector<Path>& better = improver.plan();

#pragma once

#include <vector>

#include "rail_recovery/random.hpp"
#include "rail_recovery/recovery/mix_board.hpp"

namespace rail_recovery {

class MixImprover {
 public:
  MixImprover(const RailGraph& graph, const std::vector<PricedTrain>& trains,
              const std::vector<int>* walls, const MixOptions& options, std::vector<Path> plan,
              std::vector<int> aims, double lowest_price, double highest_price);

  void run(Random& random, double max_seconds);

  const std::vector<Path>& plan() const { return plan_; }
  int rounds() const { return rounds_; }
  int kept() const { return kept_; }
  int searches() const { return board_.searches(); }

 private:
  // A train drawn with probability proportional to its lateness; -1 when nobody is late.
  int draw_late_train(Random& random) const;
  // One try with `train` first; true when the plan got better.
  bool improve(int train, Random& random);

  const std::vector<PricedTrain>& trains_;
  MixBoard board_;
  std::vector<Path> plan_;       // the current plan, which is also the safe plan
  std::vector<int> aims_;
  std::vector<int> earliest_;    // earliest arrival of each train alone
  double lowest_price_;  // of one clash, in time steps; drawn anew for every try
  double highest_price_;
  int rounds_ = 0;
  int kept_ = 0;
};

}  // namespace rail_recovery
