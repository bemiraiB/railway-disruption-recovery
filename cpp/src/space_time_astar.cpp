// space_time_astar.cpp
//
// Purpose:
//   Implement space-time A*: earliest-arrival search for one train over (state, time) that
//   respects every other train's reservations.
//
// Inputs:
//   A SearchRequest (start, earliest move time, target, horizon, distances, expansion limit).
//
// Outputs:
//   The earliest-arrival Path, or std::nullopt.
//
// Example:
//   std::optional<Path> path = find_path(graph, reservations, request);

#include "rail_recovery/space_time_astar.hpp"

#include <algorithm>
#include <cstdint>
#include <queue>
#include <stdexcept>
#include <unordered_set>

namespace rail_recovery {
namespace {

constexpr int kOffMap = -1;

struct Node {
  int state;  // kOffMap before the train enters the map
  int time;
  int parent;
};

struct QueueEntry {
  int f;
  int time;
  int node;
};

// Lowest f first; among equal f prefer later time (deeper nodes).
struct QueueOrder {
  bool operator()(const QueueEntry& a, const QueueEntry& b) const {
    if (a.f != b.f) return a.f > b.f;
    if (a.time != b.time) return a.time < b.time;
    return a.node > b.node;
  }
};

}  // namespace

std::optional<Path> find_path(const RailGraph& graph, const ReservationTable& reservations,
                              const SearchRequest& request) {
  if (request.distances == nullptr) {
    throw std::invalid_argument("find_path: distances must be provided");
  }
  const std::vector<int>& distance = *request.distances;
  const int start_distance = distance[request.start_state];
  if (start_distance == kUnreachable) return std::nullopt;

  const int num_states = graph.num_states();
  const int earliest_move = request.earliest_move_time;

  auto lower_bound = [&](int state, int time) -> int {
    if (state == kOffMap) {
      return std::max(time + 1, earliest_move) + start_distance;
    }
    const int h = distance[state];
    if (h == 0) return time;
    return std::max(time, earliest_move - 1) + h;
  };
  auto node_key = [&](int state, int time) -> std::int64_t {
    return static_cast<std::int64_t>(time) * (num_states + 1) + (state + 1);
  };

  std::vector<Node> nodes;
  std::priority_queue<QueueEntry, std::vector<QueueEntry>, QueueOrder> open;
  std::unordered_set<std::int64_t> seen;

  auto push = [&](int state, int time, int parent) {
    if (time > request.horizon) return;
    const std::int64_t k = node_key(state, time);
    if (!seen.insert(k).second) return;
    const int f = lower_bound(state, time);
    if (f > request.horizon) return;
    nodes.push_back({state, time, parent});
    open.push({f, time, static_cast<int>(nodes.size()) - 1});
  };

  push(request.off_map ? kOffMap : request.start_state, request.start_time, -1);

  int expansions = 0;
  while (!open.empty()) {
    const QueueEntry entry = open.top();
    open.pop();
    const Node node = nodes[entry.node];

    if (node.state != kOffMap && state_cell(node.state) == request.target_cell) {
      Path path;
      std::vector<int> reversed;
      int index = entry.node;
      int first_time = node.time;
      while (index >= 0 && nodes[index].state != kOffMap) {
        reversed.push_back(nodes[index].state);
        first_time = nodes[index].time;
        index = nodes[index].parent;
      }
      path.start_time = first_time;
      path.states.assign(reversed.rbegin(), reversed.rend());
      return path;
    }

    if (++expansions > request.max_expansions) return std::nullopt;

    const int next_time = node.time + 1;
    const bool may_move = next_time >= earliest_move;

    if (node.state == kOffMap) {
      push(kOffMap, next_time, entry.node);
      if (may_move &&
          reservations.is_cell_free(state_cell(request.start_state), next_time, request.agent)) {
        push(request.start_state, next_time, entry.node);
      }
      continue;
    }

    const int cell = state_cell(node.state);
    if (reservations.is_cell_free(cell, next_time, request.agent)) {
      push(node.state, next_time, entry.node);
    }
    if (!may_move) continue;
    for (const int next_state : graph.successors(node.state)) {
      if (distance[next_state] == kUnreachable) continue;
      if (reservations.is_move_free(cell, state_cell(next_state), node.time, request.agent)) {
        push(next_state, next_time, entry.node);
      }
    }
  }
  return std::nullopt;
}

}  // namespace rail_recovery
