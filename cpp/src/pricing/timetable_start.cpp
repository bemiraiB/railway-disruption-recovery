// timetable_start.cpp
//
// Purpose:
//   Implement the timetable start of adaptive resource pricing for one train.
//
// Inputs:
//   The train's AgentSpec and the current time.
//
// Outputs:
//   Its previous route, shifted in time where it is late.
//
// Example:
//   Path path = shifted_timetable(agent, current_time);

#include "rail_recovery/pricing/timetable_start.hpp"

#include <algorithm>
#include <stdexcept>
#include <string>

namespace rail_recovery {

Path shifted_timetable(const AgentSpec& agent, int current_time) {
  const Path& reference = agent.reference_path;
  const bool on_map = agent.status == AgentStatus::kOnMap;
  const int first = on_map ? agent.reference_time : reference.start_time;
  const int expected = on_map ? agent.current_state : agent.entry_state;
  if (reference.empty() || reference.state_at(first) != expected) {
    throw std::runtime_error("agent " + std::to_string(agent.id) +
                             ": no reference path that matches its state");
  }
  Path path;
  int now = current_time;  // last time step already filled in
  int planned = first + 1;
  if (on_map) {
    path.start_time = current_time;
  } else {
    now = std::max({first, agent.earliest_move_time, current_time + 1});
    path.start_time = now;
  }
  path.states.push_back(expected);
  for (; planned <= reference.arrival_time(); ++planned) {
    const int state = reference.state_at(planned);
    if (state == path.states.back()) continue;  // a planned wait: kept by `planned` below
    const int enter = std::max({now + 1, planned, agent.earliest_move_time});
    while (++now < enter) path.states.push_back(path.states.back());
    path.states.push_back(state);
  }
  return path;
}

}  // namespace rail_recovery
