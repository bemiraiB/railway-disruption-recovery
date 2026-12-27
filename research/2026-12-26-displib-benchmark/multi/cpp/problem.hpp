// problem.hpp: a DISPLIB case where a step may hold several pieces of track.
//
// Variant of the solver's problem.hpp for the Siemens (smi) and Swiss (swi) cases. New:
//  * an operation holds any number of tracks, each with its own release time;
//  * the score may count at any operation (lateness and fixed costs), not only at the exit;
//  * the exit may hold tracks, which are then never free again.
// Input: the text file written by scripts/convert_multi.py. Output: Problem.
#pragma once
#include <algorithm>
#include <string>
#include <vector>

inline constexpr int kForever = 200000000;

struct Hold {
  int track;
  int release;  // seconds the track stays closed after the operation has ended
  // Last closed second after leaving. With release 0 a track is handed over one second later
  // here, so that two trains never swap places at the same instant; tighten() removes it.
  int closed() const { return release > 0 ? release - 1 : 0; }
};

struct Operation {
  int earliest = 0;   // may not start before this second
  int duration = 0;   // seconds at least until the next operation starts
  std::vector<Hold> holds;
  int to_go = 0;      // least seconds from the start of this operation to the exit
  int exit_floor = 0; // no plan through this operation can exit before this second
  // Score: coeff * max(0, start - threshold) + increment if start >= threshold.
  int coeff = 0;
  int threshold = 0;
  int increment = 0;
  long long least_later = 0;  // least score of the operations after this one, without other trains
  std::vector<int> next;

  long long score(int start) const {
    return static_cast<long long>(coeff) * std::max(0, start - threshold) +
           (start >= threshold ? increment : 0);
  }
};

struct Train {
  std::vector<Operation> ops;
  bool scored_on_the_way = false;  // the score counts before the exit
  long long solo_cost = 0;         // cost of its best plan without other trains
};

struct Problem {
  int tracks = 0;
  std::vector<Train> trains;
  std::vector<std::vector<int>> track_neighbours;
};

struct Step {
  int op;
  int start;
};
// One train's plan: its operations in order with their start times.
using Plan = std::vector<Step>;

// What the searches minimise. Lateness only at the exit: the exit time, as in the solver for one
// track per step. Otherwise 100 for each point of the score, and the exit time to break ties.
inline constexpr long long kScorePoint = 100;
inline long long step_cost(const Train& train, int op, int start) {
  return train.scored_on_the_way ? kScorePoint * train.ops[static_cast<std::size_t>(op)].score(start) : 0;
}
inline long long plan_cost(const Train& train, const Plan& plan) {
  long long cost = plan.back().start;
  if (train.scored_on_the_way) {
    for (const Step& step : plan) cost += step_cost(train, step.op, step.start);
  }
  return cost;
}

// Calls visit(track, from, to) for every use of a track in the plan.
template <typename Visit>
void each_plan_use(const Problem& problem, int train, const Plan& plan, Visit visit) {
  const auto& ops = problem.trains[static_cast<std::size_t>(train)].ops;
  for (std::size_t k = 0; k < plan.size(); ++k) {
    for (const Hold& hold : ops[static_cast<std::size_t>(plan[k].op)].holds) {
      visit(hold.track, plan[k].start, k + 1 < plan.size() ? plan[k + 1].start + hold.closed() : kForever);
    }
  }
}

Problem load_problem(const std::string& file);
