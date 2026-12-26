// schedule.hpp: whole-timetable helpers: score, tightening and output.
#pragma once
#include <string>
#include <vector>

#include "problem.hpp"

// Both count a train by its weight.
long long exit_sum(const Problem& problem, const std::vector<Plan>& plans);
long long score(const Problem& problem, const std::vector<Plan>& plans);

struct Event {
  int time;
  int train;
  int op;
};
// Keeps the order of trains on every track and starts every operation as early as
// possible, now with the exact DISPLIB rule: a track may be handed over in the same
// second, in the order of the returned events. Changes `plans`; the score never rises.
std::vector<Event> tighten(const Problem& problem, std::vector<Plan>& plans);

// The safe plan after new delays: every train keeps its way and its place in the order of the
// timetable in `file` (lines "train op time", in the order of the events), as early as possible.
std::vector<Plan> follow_timetable(const Problem& problem, const std::string& file);
// The late timetable: every train follows the timetable in `file`, only later where its own new
// delay makes it later. Trains may clash.
std::vector<Plan> late_timetable(const Problem& problem, const std::string& file);

void write_events(const std::string& file, long long score, const std::vector<Event>& events);
