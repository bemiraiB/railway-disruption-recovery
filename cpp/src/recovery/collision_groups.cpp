// collision_groups.cpp
//
// Purpose:
//   Implement the three group rules of the MAPF-LNS2 repair for trains and the weighted
//   choice between them.
//
// Inputs:
//   The current plan and which trains clash.
//
// Outputs:
//   The trains to replan next.
//
// Example:
//   std::vector<int> group = pick_group(choose_rule(), 8);

#include <algorithm>
#include <iterator>
#include <numeric>
#include <set>
#include <vector>

#include "rail_recovery/recovery/collision_search.hpp"

namespace rail_recovery {
namespace {

// How often a group may fail to grow before it is filled up or used as it is.
constexpr int kGrowthAttempts = 50;

}  // namespace

CollisionSearch::Rule CollisionSearch::choose_rule() {
  const double sum = weights_[0] + weights_[1] + weights_[2];
  // All weights fade when no rule helps; start over before they vanish.
  if (sum < 1e-6) weights_ = {{1.0, 1.0, 1.0}};
  double ticket = random_.uniform() * (weights_[0] + weights_[1] + weights_[2]);
  for (const Rule rule : {kCollision, kFailure}) {
    const double weight = weights_[static_cast<std::size_t>(rule)];
    if (ticket < weight) return rule;
    ticket -= weight;
  }
  return kRandom;
}

int CollisionSearch::draw_by_degree(int extra) {
  std::uint64_t total = 0;
  for (std::size_t i = 0; i < clashes_.size(); ++i) total += clashes_[i].size() + extra;
  std::uint64_t ticket = random_.below(total);
  for (std::size_t i = 0; i < clashes_.size(); ++i) {
    const std::uint64_t share = clashes_[i].size() + extra;
    if (ticket < share) return static_cast<int>(i);
    ticket -= share;
  }
  return static_cast<int>(clashes_.size()) - 1;
}

int CollisionSearch::draw_from(const std::set<int>& group) {
  auto it = group.begin();
  std::advance(it, static_cast<std::ptrdiff_t>(random_.below(group.size())));
  return *it;
}

int CollisionSearch::first_met_on_walk(int train, const std::set<int>& group) {
  const Path& path = paths_[static_cast<std::size_t>(train)];
  const PricedTrain& task = trains_[static_cast<std::size_t>(train)];
  const std::size_t index = static_cast<std::size_t>(random_.below(path.states.size()));
  int state = path.states[index];
  int time = path.start_time + static_cast<int>(index);
  std::vector<int> met;
  std::vector<int> options;
  while (state_cell(state) != task.target_cell && time < path.arrival_time() + 1) {
    options.assign(1, state);  // waiting
    if (time + 1 >= task.earliest_move_time) {
      for (const int next : graph_.successors(state)) {
        if ((*task.distances)[static_cast<std::size_t>(next)] != kUnreachable) {
          options.push_back(next);
        }
      }
    }
    const int next = options[static_cast<std::size_t>(random_.below(options.size()))];
    ++time;
    met.clear();
    occupancy_.step_clashes(state_cell(state), state_cell(next), time, train, met);
    for (const int other : met) {
      if (group.count(other) == 0) return other;
    }
    state = next;
  }
  return -1;
}

std::set<int> CollisionSearch::collision_group(std::size_t size) {
  const int first = draw_by_degree(0);
  // The trains connected to the first one through clashes.
  std::set<int> component{first};
  std::vector<int> queue{first};
  for (std::size_t q = 0; q < queue.size(); ++q) {
    for (const int other : clashes_[static_cast<std::size_t>(queue[q])]) {
      if (component.insert(other).second) queue.push_back(other);
    }
  }
  if (component.size() <= size) {
    for (int tries = 0; component.size() < size && tries < kGrowthAttempts; ++tries) {
      const int met = first_met_on_walk(draw_from(component), component);
      if (met >= 0) component.insert(met);
    }
    return component;
  }
  std::set<int> group{first};
  int at = first;
  while (group.size() < size) {  // a random walk along clashes; the component is large enough
    at = draw_from(clashes_[static_cast<std::size_t>(at)]);
    group.insert(at);
  }
  return group;
}

std::set<int> CollisionSearch::failure_group(std::size_t size) {
  const int first = draw_by_degree(0);
  const PricedTrain& task = trains_[static_cast<std::size_t>(first)];
  const int cell = state_cell(task.start_state);
  std::set<int> passing;
  std::vector<int> here;
  for (int time = task.start_time; time <= occupancy_.last_time(cell); ++time) {
    here.clear();
    occupancy_.trains_on(cell, time, here);
    passing.insert(here.begin(), here.end());
  }
  passing.erase(first);
  std::vector<int> others(passing.begin(), passing.end());
  random_.shuffle(others);
  others.resize(std::min(others.size(), size - 1));
  std::set<int> group(others.begin(), others.end());
  group.insert(first);
  // Too few trains pass the start: add trains the group runs into on its way.
  for (int tries = 0; group.size() < size && tries < kGrowthAttempts; ++tries) {
    const int met = first_met_on_walk(draw_from(group), group);
    if (met >= 0) group.insert(met);
  }
  return group;
}

std::set<int> CollisionSearch::random_group(std::size_t size) {
  std::set<int> group;
  while (group.size() < size) group.insert(draw_by_degree(1));
  return group;
}

std::vector<int> CollisionSearch::pick_group(Rule rule, int size) {
  const std::size_t wanted = std::min(paths_.size(), static_cast<std::size_t>(std::max(1, size)));
  std::set<int> group;
  if (rule == kCollision) {
    group = collision_group(wanted);
  } else if (rule == kFailure) {
    group = failure_group(wanted);
  } else {
    group = random_group(wanted);
  }
  return std::vector<int>(group.begin(), group.end());
}

}  // namespace rail_recovery
