// space_time_astar.cpp
//
// Purpose:
//   Implement space-time A*: earliest-arrival search for one train over (state, time) that
//   respects every other train's reservations (and, in stay-at-target mode, only finishes
//   once no later path crosses the target cell).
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
#include <limits>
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
  std::uint64_t tie;  // creation order, or a random number when ties are broken at random
  int node;
};

// Lowest f first; among equal f prefer later time (deeper nodes, i.e. closer to the target),
// then the smaller tie value.
struct QueueOrder {
  bool operator()(const QueueEntry& a, const QueueEntry& b) const {
    if (a.f != b.f) return a.f > b.f;
    if (a.time != b.time) return a.time < b.time;
    return a.tie > b.tie;
  }
};

// SplitMix64: a fast, well-mixed hash used to draw per-node tie values.
std::uint64_t mix(std::uint64_t x) {
  x += 0x9E3779B97F4A7C15ULL;
  x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
  x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
  return x ^ (x >> 31);
}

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

  // Stay-at-target mode: the agent keeps its target cell after arriving, so it may only
  // finish once no other path uses that cell any more.
  const int holding_time = reservations.stay_at_target()
                               ? reservations.last_path_time(request.target_cell) + 1
                               : 0;

  // No path can finish before holding_time, so every node's bound is at least that (this
  // keeps the search from sweeping the whole map while it waits for the target to clear).
  auto lower_bound = [&](int state, int time) -> int {
    if (state == kOffMap) {
      return std::max(std::max(time + 1, earliest_move) + start_distance, holding_time);
    }
    const int h = distance[state];
    if (h == 0) return std::max(time, holding_time);
    return std::max(std::max(time, earliest_move - 1) + h, holding_time);
  };
  // On a heading-free graph (open grid) states of one cell are interchangeable, so a
  // cell is visited once per time step, as in classic space-time A*.
  const bool merge_headings = graph.heading_free();
  // Stay-at-target mode: after the last stored path arrives nothing moves any more, so
  // (as in MAPF-LNS) the search continues in space only: one visit per state and no waiting.
  const int static_from = reservations.stay_at_target() ? reservations.makespan() + 1
                                                        : std::numeric_limits<int>::max();
  auto node_key = [&](int state, int time) -> std::int64_t {
    const int key_state = merge_headings && state >= 0 ? encode_state(state_cell(state), 0) : state;
    const int key_time = std::min(time, static_from);
    return static_cast<std::int64_t>(key_time) * (num_states + 1) + (key_state + 1);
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
    const int index = static_cast<int>(nodes.size()) - 1;
    const std::uint64_t tie = request.random_ties
                                  ? mix(request.tie_seed + static_cast<std::uint64_t>(index))
                                  : static_cast<std::uint64_t>(index);
    open.push({f, time, tie, index});
  };

  push(request.off_map ? kOffMap : request.start_state, request.start_time, -1);

  int expansions = 0;
  while (!open.empty()) {
    const QueueEntry entry = open.top();
    open.pop();
    const Node node = nodes[entry.node];

    if (node.state != kOffMap && state_cell(node.state) == request.target_cell &&
        node.time >= holding_time) {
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
    if (node.time < static_from && reservations.is_cell_free(cell, next_time, request.agent)) {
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
