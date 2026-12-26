// order_graph.cpp
//
// Purpose:
//   Build the order graph from a plan, link and unlink users of a cell, and work out new times.
//   Closure, best plan and self-check are in order_closure.cpp and order_graph_store.cpp.
//
// Inputs:
//   See order_graph.hpp.
//
// Outputs:
//   Node times and the total delay after each change.
//
// Example:
//   OrderGraph graph(num_cells, tasks, paths);
//   long long delay = graph.total_delay();

#include "rail_recovery/ordering/order_graph.hpp"

#include <algorithm>
#include <numeric>
#include <stdexcept>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {
namespace {
constexpr int kSpareSteps = 60;  // a new route may be twice the shortest one plus this
}  // namespace

OrderGraph::OrderGraph(int num_cells, const std::vector<TrainTask>& tasks,
                       const std::vector<Path>& paths)
    : tasks_(tasks), length_(tasks.size(), 0), head_(at(num_cells), kNone),
      own_uses_(at(num_cells), kNone), hint_(at(num_cells), kNone) {
  std::vector<std::vector<int>> users(at(num_cells));
  for (int i = 0; i < static_cast<int>(tasks.size()); ++i) {
    const TrainTask& task = tasks_[at(i)];
    const Path& path = paths[at(i)];
    // The first node is fixed: the train stands where it is, or waits off the map.
    std::vector<std::pair<int, int>> steps{
        {task.off_map ? kNone : task.start_state, task.start_time}};
    int state = steps[0].first;
    for (std::size_t k = 0; k < path.states.size(); ++k) {
      if (path.states[k] == state) continue;
      state = path.states[k];
      steps.push_back({state, path.start_time + static_cast<int>(k)});
    }
    steps.push_back({kNone, path.arrival_time() + 1});  // left the map
    const int count = static_cast<int>(steps.size());
    base_.push_back(static_cast<int>(node_.size()));
    room_.push_back(std::max(count, 2 * (*task.distances)[at(task.start_state)] + kSpareSteps));
    length_[at(i)] = count;
    for (int k = 0; k < room_.back(); ++k) {
      Node node;
      node.train = i;
      node.state = k < count ? steps[at(k)].first : kNone;
      node.cell = node.state >= 0 ? state_cell(node.state) : kNone;
      node.time = steps[at(std::min(k, count - 1))].second;
      if (k == 0) {
        node.duration = std::max(task.earliest_move_time, task.start_time + 1) - task.start_time;
      }
      if (node.cell >= 0) users[at(node.cell)].push_back(static_cast<int>(node_.size()));
      node_.push_back(node);
    }
    total_ += delay(i);
  }
  for (std::size_t c = 0; c < users.size(); ++c) {
    std::sort(users[c].begin(), users[c].end(), [&](int a, int b) { return time(a) < time(b); });
    int previous = kNone;
    for (const int use : users[c]) {
      node_[at(use)].before = previous;
      (previous < 0 ? head_[c] : node_[at(previous)].behind) = use;
      previous = use;
    }
  }
  sort_first_time();
  for (int i = 0; i < num_trains(); ++i) {
    for (int node = first(i); node <= last(i); ++node) touched_.push_back(node);
  }
  if (!settle()) throw std::invalid_argument("OrderGraph: the plan has a clash");
  if (left_out_.empty()) commit();
}

int OrderGraph::earliest(int node) const {
  if (is_first(node)) return tasks_[at(train_of(node))].start_time;
  const int own = ready(node - 1);
  const int other = waits_for(node);
  return other >= 0 ? std::max(own, time(other)) : own;
}

void OrderGraph::link(int use, int before) {
  Node& node = node_[at(use)];
  const int behind = user_behind(node.cell, before);
  set(node.before, before);
  set(node.behind, behind);
  if (before >= 0) set(node_[at(before)].behind, use);
  else set(head_[at(node.cell)], use);
  touched_.push_back(use);
  if (behind < 0) return;
  set(node_[at(behind)].before, use);
  touched_.push_back(behind);
}

void OrderGraph::unlink(int use) {
  const Node& node = node_[at(use)];
  if (node.before >= 0) set(node_[at(node.before)].behind, node.behind);
  else set(head_[at(node.cell)], node.behind);
  if (node.behind < 0) return;
  set(node_[at(node.behind)].before, node.before);
  touched_.push_back(node.behind);
}

void OrderGraph::take_out(int train) {
  total_ -= delay(train);
  for (int node = first(train); node <= last(train); ++node) {
    if (cell(node) < 0) continue;
    unlink(node);
    set(node_[at(node)].cell, kNone);
  }
  set(length_[at(train)], 0);
}

bool OrderGraph::put_back(int train, const std::vector<RouteStep>& route) {
  const int count = static_cast<int>(route.size());
  if (count > room(train)) return false;
  set(length_[at(train)], count);
  for (int k = 0; k < count; ++k) {
    Node& node = node_[at(first(train) + k)];
    const RouteStep& step = route[at(k)];
    set(node.state, step.state);
    set(node.cell, step.state >= 0 ? state_cell(step.state) : kNone);
    set(node.time, step.time);
    touched_.push_back(first(train) + k);
    set_rank(first(train) + k, (static_cast<std::int64_t>(step.time) << kTieBits) + ++next_tie_);
  }
  for (int k = 0; k < count; ++k) {
    const int use = first(train) + k;
    if (cell(use) < 0) continue;
    int before = route[at(k)].after;
    // Behind an earlier visit of the same train in the same gap.
    for (int next = user_behind(cell(use), before); next >= 0 && train_of(next) == train;
         next = user_behind(cell(use), before)) {
      before = next;
    }
    link(use, before);
  }
  total_ += delay(train);
  return true;
}

void OrderGraph::enqueue(int node) {
  if (node_[at(node)].queued || !in_route(node)) return;
  node_[at(node)].queued = 1;
  queue_.push_back(node);
  std::push_heap(queue_.begin(), queue_.end(),
                 [&](int a, int b) { return node_[at(a)].rank > node_[at(b)].rank; });
}

bool OrderGraph::settle() {
  bool valid = reorder();
  queue_.clear();
  if (valid) {
    for (const int node : touched_) enqueue(node);
  }
  touched_.clear();
  while (!queue_.empty()) {
    std::pop_heap(queue_.begin(), queue_.end(),
                  [&](int a, int b) { return node_[at(a)].rank > node_[at(b)].rank; });
    const int node = queue_.back();
    queue_.pop_back();
    node_[at(node)].queued = 0;
    if (!valid) continue;
    // A train on the map stands in its cell from the start; nobody can go before it.
    if (is_first(node) && waits_for(node) >= 0 && time(waits_for(node)) > time(node)) valid = false;
    const int start = earliest(node);
    if (start == time(node)) continue;
    const bool leaves = node == last(train_of(node));
    if (leaves) {
      total_ += start - time(node);
      if (total_ > limit_) valid = false;
    }
    set(node_[at(node)].time, start);
    if (!leaves) enqueue(node + 1);
    const int use = ending(node);
    if (use >= 0 && node_[at(use)].behind >= 0) enqueue(node_[at(use)].behind);
  }
  return valid;
}

}  // namespace rail_recovery
