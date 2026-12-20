// delay_propagation.cpp
//
// Purpose:
//   Implement delay propagation: replay every train's previous route while keeping the order
//   of visitors in each cell, so the repaired plan is conflict-free and deadlock-free.
//
// Inputs:
//   The rail graph, agents with reference paths, the current time and a time guard.
//
// Outputs:
//   One Path per agent, or std::nullopt with an error message.
//
// Example:
//   std::string error;
//   auto paths = propagate_delays(graph, agents, now, max_time, &error);

#include "rail_recovery/delay_propagation.hpp"

#include <algorithm>
#include <tuple>

namespace rail_recovery {
namespace {

// A train's remaining route: the distinct states it still has to pass through,
// with the time the previous plan reached each of them.
struct Route {
  std::vector<int> states;
  std::vector<int> planned_times;
  int progress = -1;  // index of the current state; -1 while off the map
};

struct Visit {
  int planned_time;
  int agent;
  int route_index;
};

bool build_route(const AgentSpec& agent, Route* route, std::string* error) {
  const Path& reference = agent.reference_path;
  if (reference.empty()) {
    *error = "agent " + std::to_string(agent.id) + " has no reference path";
    return false;
  }
  int first_time = reference.start_time;
  if (agent.status == AgentStatus::kOnMap) {
    if (reference.state_at(agent.reference_time) != agent.current_state) {
      *error = "agent " + std::to_string(agent.id) +
               ": current state does not match the reference path at reference_time";
      return false;
    }
    first_time = agent.reference_time;
    route->progress = 0;
  } else {
    route->progress = -1;
  }
  for (int time = first_time; time <= reference.arrival_time(); ++time) {
    const int state = reference.state_at(time);
    if (route->states.empty() || route->states.back() != state) {
      route->states.push_back(state);
      route->planned_times.push_back(time);
    }
  }
  if (agent.status == AgentStatus::kOffMap && route->states.front() != agent.entry_state) {
    *error = "agent " + std::to_string(agent.id) +
             ": reference path does not start at the entry state";
    return false;
  }
  return true;
}

}  // namespace

std::optional<std::vector<Path>> propagate_delays(const RailGraph& graph,
                                                  const std::vector<AgentSpec>& agents,
                                                  int current_time, int max_time,
                                                  std::string* error) {
  const int num_agents = static_cast<int>(agents.size());
  std::vector<Route> routes(num_agents);
  std::vector<Path> paths(num_agents);
  std::vector<bool> active(num_agents, false);
  std::vector<int> occupant(graph.num_cells(), -1);
  std::vector<std::vector<Visit>> visits(graph.num_cells());

  for (int i = 0; i < num_agents; ++i) {
    if (agents[i].status == AgentStatus::kDone) continue;
    if (!build_route(agents[i], &routes[i], error)) return std::nullopt;
    active[i] = true;
    const Route& route = routes[i];
    if (route.progress == 0) {
      const int cell = state_cell(route.states[0]);
      if (occupant[cell] >= 0) {
        *error = "two trains occupy the same cell at the current time";
        return std::nullopt;
      }
      occupant[cell] = i;
      paths[i].start_time = current_time;
      paths[i].states.push_back(route.states[0]);
      if (route.states.size() == 1) {
        *error = "agent " + std::to_string(agents[i].id) + " is on the map at its target";
        return std::nullopt;
      }
    }
    for (int k = route.progress + 1; k < static_cast<int>(route.states.size()); ++k) {
      visits[state_cell(route.states[k])].push_back({route.planned_times[k], i, k});
    }
  }
  for (auto& cell_visits : visits) {
    std::sort(cell_visits.begin(), cell_visits.end(), [](const Visit& a, const Visit& b) {
      return std::tie(a.planned_time, a.agent, a.route_index) <
             std::tie(b.planned_time, b.agent, b.route_index);
    });
  }
  std::vector<std::size_t> next_visit(graph.num_cells(), 0);

  int remaining = static_cast<int>(std::count(active.begin(), active.end(), true));
  std::vector<bool> moves(num_agents, false);
  std::vector<bool> ready(num_agents, false);
  std::vector<int> waits_for(num_agents, -1);
  for (int time = current_time; remaining > 0; ++time) {
    if (time >= max_time) {
      *error = "delay propagation made no full progress before the time limit";
      return std::nullopt;
    }
    const int next_time = time + 1;
    std::fill(moves.begin(), moves.end(), false);

    // A train is ready when it may enter its next cell apart from that cell's
    // occupant. waits_for[i] is the occupant it waits for, or -1.
    std::fill(waits_for.begin(), waits_for.end(), -1);
    std::fill(ready.begin(), ready.end(), false);
    for (int i = 0; i < num_agents; ++i) {
      if (!active[i]) continue;
      const Route& route = routes[i];
      const int k = route.progress + 1;
      if (next_time < agents[i].earliest_move_time) continue;
      if (next_time < route.planned_times[k]) continue;
      const int cell = state_cell(route.states[k]);
      const auto& queue = visits[cell];
      const std::size_t head = next_visit[cell];
      if (head >= queue.size() || queue[head].agent != i || queue[head].route_index != k) {
        continue;
      }
      ready[i] = true;
      waits_for[i] = occupant[cell];
    }

    // Fixed point: a ready train moves when its next cell is free or its occupant
    // moves in the same step (following). Flatland also lets trains rotate around
    // a loop in one step, so a closed chain of ready trains moves together.
    bool changed = true;
    while (changed) {
      changed = false;
      for (int i = 0; i < num_agents; ++i) {
        if (!ready[i] || moves[i]) continue;
        if (waits_for[i] < 0 || moves[waits_for[i]]) {
          moves[i] = true;
          changed = true;
        }
      }
      if (changed) continue;
      for (int i = 0; i < num_agents && !changed; ++i) {
        if (!ready[i] || moves[i]) continue;
        int length = 1;
        int j = waits_for[i];
        while (j >= 0 && j != i && ready[j] && !moves[j] && length <= num_agents) {
          j = waits_for[j];
          ++length;
        }
        if (j != i || length < 3) continue;  // two trains would swap: never allowed
        j = i;
        do {
          moves[j] = true;
          j = waits_for[j];
        } while (j != i);
        changed = true;
      }
    }

    // Apply the moves: vacate old cells first, then occupy the new ones.
    for (int i = 0; i < num_agents; ++i) {
      if (moves[i] && routes[i].progress >= 0) {
        const int cell = state_cell(routes[i].states[routes[i].progress]);
        if (occupant[cell] == i) occupant[cell] = -1;
      }
    }
    for (int i = 0; i < num_agents; ++i) {
      if (!active[i]) continue;
      Route& route = routes[i];
      if (moves[i]) {
        ++route.progress;
        const int cell = state_cell(route.states[route.progress]);
        ++next_visit[cell];
        if (paths[i].states.empty()) paths[i].start_time = next_time;
        paths[i].states.push_back(route.states[route.progress]);
        if (route.progress + 1 == static_cast<int>(route.states.size())) {
          active[i] = false;  // arrived; Flatland removes the train from the map
          --remaining;
        } else {
          occupant[cell] = i;
        }
      } else if (route.progress >= 0) {
        paths[i].states.push_back(route.states[route.progress]);
      }
    }
  }
  return paths;
}

}  // namespace rail_recovery
