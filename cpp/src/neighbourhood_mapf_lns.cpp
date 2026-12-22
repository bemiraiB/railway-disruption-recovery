// LnsSession: the neighbourhood rules of MAPF-LNS (Li et al., IJCAI 2021).
//
// Purpose:
//   Re-implement, from the paper and from the observed behaviour of the
//   authors' reference program (no code copied), the three destroy rules and
//   the adaptive choice between them:
//     agent-based: the most delayed train outside a tabu list, plus the trains
//       its restricted random walks bump into (walks that could still beat its
//       current arrival), repeated from random points and random members of
//       the group, at most 10 extra walks;
//     map-based: trains that visit a random intersection (a cell of degree 3
//       or more) around a random time, widened breadth-first to nearby
//       intersections until the group is full;
//     random: trains drawn uniformly at random;
//     adaptive: roulette-wheel choice by weight; after each iteration the
//       weight moves towards the cost saved per replanned train (reaction
//       factor 0.01) or decays by 1% when nothing was saved.
//
// Inputs:
//   The group size, the current plans and reservation table, the rail graph
//   and the session's random generator.
//
// Outputs:
//   A group of train indices. An empty group means the rule found no usable
//   group this iteration (the agent-based rule when no train outside the tabu
//   list is delayed, or when it found fewer than two trains).
//
// Example:
//   // Inside LnsSession::select_neighbourhood():
//   std::vector<int> group = agent_based_neighbourhood(8);

#include <algorithm>
#include <cstddef>
#include <deque>
#include <iterator>
#include <set>
#include <vector>

#include "rail_recovery/lns_session.hpp"

namespace rail_recovery {
namespace {

constexpr double kReactionFactor = 0.01;  // the paper's r
constexpr double kDecayFactor = 0.01;     // reference program: weight decay on no gain
constexpr int kExtraWalks = 10;           // the paper: at most 10 iterations

}  // namespace

int LnsSession::choose_adaptive_rule() {
  double sum = 0.0;
  for (const double w : adaptive_weights_) sum += w;
  const double ticket = random_.uniform() * sum;
  double threshold = adaptive_weights_[0];
  int rule = 0;
  while (threshold < ticket && rule + 1 < static_cast<int>(adaptive_weights_.size())) {
    ++rule;
    threshold += adaptive_weights_[rule];
  }
  return rule;
}

void LnsSession::update_adaptive_weight(int rule, long long improvement, int group_size) {
  if (rule < 0 || rule >= static_cast<int>(adaptive_weights_.size())) return;
  double& weight = adaptive_weights_[rule];
  if (improvement > 0 && group_size > 0) {
    weight = kReactionFactor * static_cast<double>(improvement) / group_size +
             (1.0 - kReactionFactor) * weight;
  } else {
    weight *= 1.0 - kDecayFactor;
  }
}

int LnsSession::most_delayed_outside_tabu() {
  int best = -1;
  long long best_delay = -1;
  for (const int i : active_) {
    if (tabu_[i]) continue;
    const long long d = delay_of(i);
    if (d > best_delay) {
      best = i;
      best_delay = d;
    }
  }
  if (best < 0 || best_delay <= 0) {
    std::fill(tabu_.begin(), tabu_.end(), 0);
    tabu_count_ = 0;
    return -1;
  }
  tabu_[best] = 1;
  if (++tabu_count_ == static_cast<int>(active_.size())) {
    std::fill(tabu_.begin(), tabu_.end(), 0);
    tabu_count_ = 0;
  }
  return best;
}

void LnsSession::random_walk(int agent, int index, std::set<int>& group, int size) {
  const Path& path = paths_[agent];
  if (path.empty()) return;
  const std::vector<int>& dist = distances(agents_[agent].target_cell);
  const int arrival = path.arrival_time();
  const int earliest_move = agents_[agent].earliest_move_time;
  int state = path.states[static_cast<std::size_t>(index)];
  std::vector<int> options;
  for (int t = path.start_time + index; t < arrival; ++t) {
    options.clear();
    if (t + 1 >= earliest_move) {
      const std::vector<int>& next = graph_->successors(state);
      options.assign(next.begin(), next.end());
    }
    options.push_back(state);  // waiting
    bool moved = false;
    while (!options.empty()) {
      const std::size_t k = static_cast<std::size_t>(random_.below(options.size()));
      const int next = options[k];
      if (dist[next] != kUnreachable && t + 1 + dist[next] < arrival) {
        const int from = state_cell(state);
        const int to = state_cell(next);
        const int vertex = reservations_.path_occupant(to, t + 1);
        if (vertex >= 0 && vertex != agent) group.insert(vertex);
        const int swap = reservations_.path_occupant(to, t);
        if (swap >= 0 && swap != agent && reservations_.path_occupant(from, t + 1) == swap) {
          group.insert(swap);
        }
        state = next;
        moved = true;
        break;
      }
      options.erase(options.begin() + static_cast<std::ptrdiff_t>(k));
    }
    if (!moved || static_cast<int>(group.size()) >= size) break;
  }
}

std::vector<int> LnsSession::agent_based_neighbourhood(int size) {
  if (size >= static_cast<int>(active_.size())) return active_;
  int agent = most_delayed_outside_tabu();
  if (agent < 0) return {};
  return walk_group(agent, size);
}

std::vector<int> LnsSession::delay_walk_neighbourhood(int size) {
  if (size >= static_cast<int>(active_.size())) return active_;
  long long total = 0;
  for (const int i : active_) total += delay_of(i);
  if (total <= 0) return {};
  long long ticket =
      static_cast<long long>(random_.below(static_cast<std::uint64_t>(total)));
  for (const int i : active_) {
    ticket -= delay_of(i);
    if (ticket < 0) return walk_group(i, size);
  }
  return {};
}

// The seed train and the trains its random walks run into, up to `size`.
std::vector<int> LnsSession::walk_group(int agent, int size) {
  std::set<int> group{agent};
  random_walk(agent, 0, group, size);
  for (int walk = 0; static_cast<int>(group.size()) < size && walk < kExtraWalks; ++walk) {
    const int index = static_cast<int>(random_.below(paths_[agent].states.size()));
    random_walk(agent, index, group, size);
    auto pick = group.begin();
    std::advance(pick, static_cast<std::ptrdiff_t>(random_.below(group.size())));
    agent = *pick;
  }
  if (group.size() < 2) return {};
  return std::vector<int>(group.begin(), group.end());
}

void LnsSession::collect_intersection_agents(int cell, std::set<int>& group, int size) {
  const int last = reservations_.last_path_time(cell);
  if (last <= current_time_) return;
  const int t0 = current_time_ + static_cast<int>(random_.below(last - current_time_));
  const int first = reservations_.path_occupant(cell, t0);
  if (first >= 0) group.insert(first);
  for (int delta = 1; t0 - delta >= current_time_ || t0 + delta <= last; ++delta) {
    for (const int t : {t0 - delta, t0 + delta}) {
      if (t < current_time_ || t > last) continue;
      const int other = reservations_.path_occupant(cell, t);
      if (other < 0) continue;
      group.insert(other);
      if (static_cast<int>(group.size()) == size) return;
    }
  }
}

std::vector<int> LnsSession::map_based_neighbourhood(int size) {
  if (intersections_.empty()) {
    for (int cell = 0; cell < graph_->num_cells(); ++cell) {
      if (graph_->cell_neighbours(cell).size() >= 3) intersections_.push_back(cell);
    }
    if (intersections_.empty()) return {};
  }
  const int start = intersections_[random_.below(intersections_.size())];
  std::set<int> group;
  collect_intersection_agents(start, group, size);
  if (static_cast<int>(group.size()) < size) {
    std::vector<char> seen(static_cast<std::size_t>(graph_->num_cells()), 0);
    std::deque<int> queue{start};
    seen[start] = 1;
    while (!queue.empty() && static_cast<int>(group.size()) < size) {
      const int cell = queue.front();
      queue.pop_front();
      for (const int next : graph_->cell_neighbours(cell)) {
        if (seen[next]) continue;
        seen[next] = 1;
        queue.push_back(next);
        if (graph_->cell_neighbours(next).size() >= 3) {
          collect_intersection_agents(next, group, size);
          if (static_cast<int>(group.size()) == size) break;
        }
      }
    }
  }
  std::vector<int> result(group.begin(), group.end());
  if (static_cast<int>(result.size()) > size) {
    random_.shuffle(result);
    result.resize(static_cast<std::size_t>(size));
  }
  return result;
}

std::vector<int> LnsSession::random_neighbourhood(int size) {
  std::vector<int> group = active_;
  if (static_cast<int>(group.size()) > size) {
    random_.shuffle(group);
    group.resize(static_cast<std::size_t>(size));
  }
  return group;
}

}  // namespace rail_recovery
