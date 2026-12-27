// schedule.hpp: whole-timetable helpers: score, tightening and output.
#pragma once
#include <string>
#include <vector>

#include "problem.hpp"

long long score(const Problem& problem, const std::vector<Plan>& plans);

struct Event {
  int time;
  int train;
  int op;
};
// Keeps the order of trains on every track and starts every operation as early as possible, now
// with the exact DISPLIB rule: with release 0 a track may be handed over in the same second.
std::vector<Event> tighten(const Problem& problem, std::vector<Plan>& plans);

void write_events(const std::string& file, long long score, const std::vector<Event>& events);
