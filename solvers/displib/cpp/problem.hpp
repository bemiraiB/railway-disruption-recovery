// problem.hpp: a DISPLIB train dispatching case, as the solver sees it.
//
// Every train has a list of operations in topological order. An operation holds
// at most one piece of track (the Norwegian cases) from its start until the next
// operation of the train starts, with release time 0. The score is the total
// lateness in seconds at the last operation.
//
// Input: the text file written by scripts/convert.py. Output: Problem.
#pragma once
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
  int solo_exit = 0;  // earliest exit without other trains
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

Problem load_problem(const std::string& file);
