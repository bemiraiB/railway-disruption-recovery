// LnsSession: choosing and ordering the repair group of one LNS iteration.
//
// Purpose:
//   Pick which trains are replanned together (the neighbourhood) and the
//   order in which they are replanned. The MAPF-LNS rules are dispatched from
//   here and live in neighbourhood_mapf_lns.cpp.
//
// Inputs:
//   The group size, a NeighbourhoodStrategy or ReplanOrder, the current plans
//   and delays, and the session's random generator.
//
// Outputs:
//   A vector of train indices (select_neighbourhood) or the same vector
//   reordered in place (order_group).
//
// Example:
//   // Inside LnsSession::run():
//   std::vector<int> group = select_neighbourhood(8, NeighbourhoodStrategy::kDelayBased,
//                                              SearchMode::kOriginal);
//   order_group(group, ReplanOrder::kLongestRouteFirst);

#include <algorithm>
#include <vector>

#include "rail_recovery/lns_session.hpp"

namespace rail_recovery {

std::vector<int> LnsSession::select_neighbourhood(int size, NeighbourhoodStrategy strategy,
                                                  SearchMode mode) {
  switch (strategy) {
    case NeighbourhoodStrategy::kAgentBased:
      return agent_based_neighbourhood(size);
    case NeighbourhoodStrategy::kMapBased:
      return map_based_neighbourhood(size);
    case NeighbourhoodStrategy::kAdaptive:
      last_rule_ = choose_adaptive_rule();
      if (last_rule_ == kRuleAgentBased) return agent_based_neighbourhood(size);
      if (last_rule_ == kRuleMapBased) return map_based_neighbourhood(size);
      return random_neighbourhood(size);
    case NeighbourhoodStrategy::kDelayWalk:
      return delay_walk_neighbourhood(size);
    case NeighbourhoodStrategy::kRandom:
      if (mode == SearchMode::kOriginal) return random_neighbourhood(size);
      break;
    case NeighbourhoodStrategy::kDelayBased:
      break;
  }

  // Our own rules (kDelayBased in any mode, kRandom in legacy mode).
  std::vector<int> group;
  std::vector<char> chosen(agents_.size(), 0);

  if (strategy == NeighbourhoodStrategy::kDelayBased) {
    long long total = 0;
    for (const int i : active_) total += std::max(0LL, delay_of(i));
    if (total > 0) {
      // Seed train: picked with probability proportional to its delay.
      double ticket = random_.uniform() * static_cast<double>(total);
      int seed_agent = active_.back();
      for (const int i : active_) {
        const long long d = std::max(0LL, delay_of(i));
        if (d == 0) continue;
        if (ticket < static_cast<double>(d)) {
          seed_agent = i;
          break;
        }
        ticket -= static_cast<double>(d);
      }
      group.push_back(seed_agent);
      chosen[seed_agent] = 1;

      // Cells on the seed train's shortest route.
      const std::vector<int>& dist = distances(agents_[seed_agent].target_cell);
      std::vector<char> on_route(graph_->num_cells(), 0);
      int state = start_state(seed_agent);
      on_route[state_cell(state)] = 1;
      while (dist[state] > 0) {
        for (const int next : graph_->successors(state)) {
          if (dist[next] == dist[state] - 1) {
            state = next;
            break;
          }
        }
        on_route[state_cell(state)] = 1;
      }
      // Trains whose current plan uses one of those cells are in its way.
      std::vector<int> blockers;
      for (const int i : active_) {
        if (chosen[i]) continue;
        for (const int s : paths_[i].states) {
          if (on_route[state_cell(s)]) {
            blockers.push_back(i);
            break;
          }
        }
      }
      random_.shuffle(blockers);
      for (const int i : blockers) {
        if (static_cast<int>(group.size()) >= size) break;
        group.push_back(i);
        chosen[i] = 1;
      }
    }
  }

  // Fill the rest uniformly at random.
  if (static_cast<int>(group.size()) < size) {
    std::vector<int> rest;
    for (const int i : active_) {
      if (!chosen[i]) rest.push_back(i);
    }
    random_.shuffle(rest);
    for (const int i : rest) {
      if (static_cast<int>(group.size()) >= size) break;
      group.push_back(i);
    }
  }
  return group;
}

void LnsSession::order_group(std::vector<int>& group, ReplanOrder order) {
  const auto travel = [&](int a) { return free_flow_[a] - agents_[a].earliest_move_time; };
  switch (order) {
    case ReplanOrder::kRandom:
      random_.shuffle(group);
      break;
    case ReplanOrder::kMostDelayedFirst:
      std::sort(group.begin(), group.end(), [&](int a, int b) {
        const long long da = delay_of(a);
        const long long db = delay_of(b);
        return da != db ? da > db : a < b;
      });
      break;
    case ReplanOrder::kShortestRouteFirst:
      std::sort(group.begin(), group.end(), [&](int a, int b) {
        return travel(a) != travel(b) ? travel(a) < travel(b) : a < b;
      });
      break;
    case ReplanOrder::kLongestRouteFirst:
      std::sort(group.begin(), group.end(), [&](int a, int b) {
        return travel(a) != travel(b) ? travel(a) > travel(b) : a < b;
      });
      break;
    case ReplanOrder::kAgentId:
      std::sort(group.begin(), group.end(),
                [&](int a, int b) { return agents_[a].id < agents_[b].id; });
      break;
  }
}

}  // namespace rail_recovery
