// problem.hpp: a DISPLIB train dispatching case, as the solver sees it.
//
// Every train has a list of operations in topological order. An operation holds
// at most one piece of track (the Norwegian cases) from its start until the next
// operation of the train starts, and for `release` seconds more. The score is the total
// lateness in seconds at the last operation.
//
// Input: the text file written by scripts/convert.py. Output: Problem.
#pragma once
#include <algorithm>
#include <string>
#include <vector>

struct Operation {
  int earliest = 0;   // may not start before this second
  int duration = 0;   // seconds at least until the next operation starts
  int track = -1;     // the piece of track held, -1: none
  int to_go = 0;      // least seconds from the start of this operation to the exit
  int exit_floor = 0; // no plan through this operation can exit before this second
  std::vector<int> next;
};

struct Train {
  std::vector<Operation> ops;
  int due = 0;        // the score counts seconds after this at the exit
  int weight = 1;     // what one second late costs (see priority.hpp)
  int solo_exit = 0;  // earliest exit without other trains that still counts
  // Exits before this second count as this second (0: every second earlier is a gain).
  int counts_from = 0;
};

struct Problem {
  int tracks = 0;
  int release = 0;    // seconds a track stays closed after a train has left it
  // Last closed second after leaving. With release 0 a track is handed over one second
  // later here, so that two trains never swap places at the same instant.
  int closed_after() const { return release > 0 ? release - 1 : 0; }
  std::vector<Train> trains;
  std::vector<std::vector<int>> track_neighbours;
};

struct Step {
  int op;
  int start;
};
// One train's plan: its operations in order with their start times.
using Plan = std::vector<Step>;

// When the train exits, as the searches count it.
inline int counted_exit(const Train& train, const Plan& plan) {
  return std::max(plan.back().start, train.counts_from);
}

// What that exit costs. Only differences between plans of the same trains mean something.
inline long long exit_cost(const Train& train, int exit) {
  return static_cast<long long>(train.weight) * exit;
}

Problem load_problem(const std::string& file);
