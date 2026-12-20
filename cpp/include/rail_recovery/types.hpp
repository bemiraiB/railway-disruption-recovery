// Plain data types shared by the planner, the LNS session and the bindings.
//
// Purpose:
//   Define the value types that cross module boundaries: paths, train
//   snapshots, solver settings, segment requests and results, and the
//   anytime curve.
//
// Inputs:
//   None (header of plain structs and enums).
//
// Outputs:
//   Types used by RailGraph users, LnsSession, RepairSolver and bindings.cpp.
//
// Example:
//   SegmentRequest request;
//   request.group_size = 16;
//   request.max_seconds = 0.5;

#pragma once

#include <cstdint>
#include <limits>
#include <string>
#include <vector>

namespace rail_recovery {

// A train's planned trajectory. states[k] is the (cell, heading) state the train
// occupies at time start_time + k. The train is off the map before start_time and
// leaves the map when it reaches its target, at arrival_time().
struct Path {
  int start_time = 0;
  std::vector<int> states;

  bool empty() const { return states.empty(); }
  int arrival_time() const { return start_time + static_cast<int>(states.size()) - 1; }
  // State at `time`, or -1 when the train is not on the map at that time.
  int state_at(int time) const {
    if (time < start_time || time > arrival_time()) return -1;
    return states[static_cast<std::size_t>(time - start_time)];
  }
};

enum class AgentStatus : int {
  kOffMap = 0,  // waiting to enter the map at its entry state
  kOnMap = 1,   // on the map at current_state
  kDone = 2,    // already at its target; ignored by the planner
};

// What the planner knows about one train at the moment of replanning.
struct AgentSpec {
  int id = 0;
  AgentStatus status = AgentStatus::kOffMap;
  int current_state = -1;      // state at current_time, for kOnMap
  int entry_state = -1;        // state the train enters the map in, for kOffMap
  int target_cell = -1;
  int earliest_move_time = 0;  // first time step the train may occupy a new state
  // Previous plan, used by delay propagation. Empty when there is none.
  Path reference_path;
  // Time in reference_path whose state matches the train's actual state,
  // or -1 when the train has not entered the map yet.
  int reference_time = -1;
};

enum class InitialSolution : int {
  kPrioritizedPlanning = 0,  // plan trains one by one from scratch
  kDelayPropagation = 1,     // keep the previous routes and their order through each cell
};

enum class NeighbourhoodStrategy : int {
  kRandom = 0,      // uniformly random trains
  kDelayBased = 1,  // a delayed train together with the trains on its shortest route
};

enum class ReplanOrder : int {
  kRandom = 0,
  kMostDelayedFirst = 1,
  kShortestRouteFirst = 2,
  kAgentId = 3,
  kLongestRouteFirst = 4,  // longest free-flow travel time first (mirror of kShortestRouteFirst)
};

struct LnsSettings {
  double time_budget_seconds = 1.0;  // <= 0 means no time limit
  int max_iterations = -1;           // < 0 means no iteration limit
  int group_size = 8;                // number of trains replanned per iteration
  NeighbourhoodStrategy neighbourhood = NeighbourhoodStrategy::kRandom;
  ReplanOrder replan_order = ReplanOrder::kRandom;
  std::uint64_t seed = 0;
  bool stop_at_zero_delay = true;  // stop early once no train is delayed (proven optimal)
  int max_expansions_per_search = 2000000;
};

// One point of the anytime curve: the incumbent after `elapsed_seconds`.
struct AnytimePoint {
  double elapsed_seconds = 0.0;
  int iteration = 0;
  long long total_delay = 0;
  long long sum_of_costs = 0;
};

// One LNS segment: run iterations with a fixed action until a limit is reached.
struct SegmentRequest {
  int group_size = 8;
  NeighbourhoodStrategy neighbourhood = NeighbourhoodStrategy::kDelayBased;
  ReplanOrder order = ReplanOrder::kRandom;
  double max_seconds = std::numeric_limits<double>::infinity();  // <= 0: run no iteration
  int max_iterations = -1;                                       // < 0: no iteration limit
  bool stop_at_zero_delay = true;
};

// What one segment did. Improvement times are on the session clock and
// iteration numbers count across the whole session.
struct SegmentResult {
  int iterations = 0;
  int accepted = 0;
  int failed = 0;
  long long delay_before = 0;
  long long delay_after = 0;
  double seconds = 0.0;
  std::vector<AnytimePoint> improvements;
};

struct SolveResult {
  bool success = false;
  std::string message;
  std::vector<AnytimePoint> curve;
  int iterations = 0;
  int accepted_iterations = 0;
  int failed_iterations = 0;
  double runtime_seconds = 0.0;
  double initial_solution_seconds = 0.0;
  long long initial_delay = 0;
  long long final_delay = 0;
  long long sum_of_costs = 0;
  std::vector<Path> paths;               // indexed like the input agents
  std::vector<int> free_flow_arrivals;   // -1 for done or unreachable trains
};

}  // namespace rail_recovery
