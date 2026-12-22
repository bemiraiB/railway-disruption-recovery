// The first plan for pricing when trains keep their running timetable.
//
// Purpose:
//   Shift one train's previous route to what it can still do after the
//   disruption, ignoring all other trains: same route, never earlier than
//   planned, and no move before a broken-down train can move again. Trains
//   that are on time keep their exact timetable, so clashes appear only where
//   late trains get in the way.
//
// Inputs:
//   An AgentSpec with its reference path, and the current time.
//
// Outputs:
//   The shifted Path; std::runtime_error when the reference path is missing
//   or does not match the train's state.
//
// Example:
//   Path path = shifted_timetable(agent, current_time);

#pragma once

#include "rail_recovery/types.hpp"

namespace rail_recovery {

Path shifted_timetable(const AgentSpec& agent, int current_time);

}  // namespace rail_recovery
