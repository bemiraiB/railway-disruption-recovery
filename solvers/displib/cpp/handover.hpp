// handover.hpp: how long route repair may go on before the train-order search takes over.
//
// Route repair runs in short windows. It stops when a window removed less than a small
// share of the lateness that could still be avoided, or when only the time kept for the
// order search is left. Which method repairs the routes does not matter here.
#pragma once
#include <algorithm>

#include "clock.hpp"

struct HandoverRule {
  double least_gain = 0;  // share of the avoidable lateness a window must remove; 0: no early stop
  double window = 0.5;    // seconds
};

// `repair(until)` improves the plan until that time; `lateness()` is its score now, and
// `floor` a lower bound of it. With least_gain 0 there is a single window.
template <typename Repair, typename Lateness>
void repair_until_stalled(const HandoverRule& rule, const Deadline& clock, double until,
                          long long floor, Repair repair, Lateness lateness) {
  if (rule.least_gain <= 0) {
    repair(until);
    return;
  }
  long long before = lateness();
  while (clock.seconds() < until) {
    repair(std::min(until, clock.seconds() + rule.window));
    const long long now = lateness();
    if (static_cast<double>(before - now) < rule.least_gain * static_cast<double>(now - floor)) {
      return;
    }
    if (now <= floor) return;
    before = now;
  }
}
