// order_ranks.cpp
//
// Purpose:
//   Keep the nodes of an OrderGraph in topological order while its edges change. Only nodes
//   between the two ends of a new edge are looked at, as in the dynamic topological sort of
//   Pearce and Kelly (ACM JEA, 2006).
//
// Inputs:
//   The nodes touched by a change.
//
// Outputs:
//   New ranks, or the news that the change closes a circle (a deadlock).
//
// Example:
//   if (!reorder()) return false;  // deadlock

#include <algorithm>

#include "rail_recovery/ordering/order_graph.hpp"

namespace rail_recovery {

// Edges that still point backwards are skipped by place(), so each edge is settled once and
// stays settled; the last edge of a circle finds the rest of it.
bool OrderGraph::reorder() {
  edges_.clear();
  const auto check = [&](int from, int to) {
    const std::int64_t span = node_[at(from)].rank - node_[at(to)].rank;
    if (span > 0) edges_.push_back({span, from, to});
  };
  for (const int node : touched_) {
    if (!in_route(node)) continue;
    if (!is_first(node)) check(node - 1, node);
    const int other = waits_for(node);
    if (other >= 0) check(other, node);
  }
  // The widest first: it usually settles the narrower ones on the way.
  std::sort(edges_.begin(), edges_.end(),
            [](const BackEdge& a, const BackEdge& b) { return a.span > b.span; });
  for (const BackEdge& edge : edges_) {
    if (!place(edge.from, edge.to)) return false;
  }
  return true;
}

// Moves `from` and what it depends on before `to` and what depends on that.
bool OrderGraph::place(int from, int to) {
  const std::int64_t low = node_[at(to)].rank;
  const std::int64_t high = node_[at(from)].rank;
  if (high < low) return true;
  ahead_.assign(1, to);
  back_.assign(1, from);
  node_[at(to)].mark = node_[at(from)].mark = 0;
  bool circle = false;
  for (std::size_t k = 0; !circle && k < ahead_.size(); ++k) {
    const int node = ahead_[k];
    const auto visit = [&](int next) {
      if (next < 0 || node_[at(next)].rank > high) return;
      if (node_[at(next)].rank < node_[at(node)].rank) return;
      if (next == from) circle = true;
      if (node_[at(next)].mark >= 0) return;
      node_[at(next)].mark = 0;
      ahead_.push_back(next);
    };
    visit(node != last(train_of(node)) ? node + 1 : kNone);
    visit(waiting(node));
  }
  for (std::size_t k = 0; !circle && k < back_.size(); ++k) {
    const int node = back_[k];
    const auto visit = [&](int previous) {
      if (previous < 0 || node_[at(previous)].rank < low) return;
      if (node_[at(previous)].rank > node_[at(node)].rank) return;
      if (node_[at(previous)].mark >= 0) return;
      node_[at(previous)].mark = 0;
      back_.push_back(previous);
    };
    visit(!is_first(node) ? node - 1 : kNone);
    visit(waits_for(node));
  }
  const auto by_rank = [&](int a, int b) { return node_[at(a)].rank < node_[at(b)].rank; };
  for (const int node : ahead_) node_[at(node)].mark = kNone;
  for (const int node : back_) node_[at(node)].mark = kNone;
  if (circle) return false;
  std::sort(ahead_.begin(), ahead_.end(), by_rank);
  std::sort(back_.begin(), back_.end(), by_rank);
  back_.insert(back_.end(), ahead_.begin(), ahead_.end());
  ranks_.clear();
  for (const int node : back_) ranks_.push_back(node_[at(node)].rank);
  std::sort(ranks_.begin(), ranks_.end());
  for (std::size_t k = 0; k < back_.size(); ++k) set_rank(back_[k], ranks_[k]);
  return true;
}

// The first order comes from the times of the plan; nodes with the same time are sorted by
// their edges. Trains that rotate in a ring have no such order and are taken out.
void OrderGraph::sort_first_time() {
  while (true) {
    std::vector<int> nodes;
    for (int i = 0; i < num_trains(); ++i) {
      for (int node = first(i); node <= last(i); ++node) nodes.push_back(node);
    }
    queue_.clear();
    for (const int node : nodes) {
      node_[at(node)].degree = (is_first(node) ? 0 : 1) + (waits_for(node) >= 0 ? 1 : 0);
      if (node_[at(node)].degree == 0) queue_.push_back(node);
    }
    for (std::size_t k = 0; k < queue_.size(); ++k) {
      const int node = queue_[k];
      node_[at(node)].rank = static_cast<std::int64_t>(k);
      const int next = waiting(node);
      if (next >= 0 && --node_[at(next)].degree == 0) queue_.push_back(next);
      if (node != last(train_of(node)) && --node_[at(node + 1)].degree == 0) {
        queue_.push_back(node + 1);
      }
    }
    if (queue_.size() == nodes.size()) break;
    for (const int train : trains_in_circle(nodes)) {
      left_out_.push_back(train);
      take_out(train);
    }
  }
  sort_by_time();
}

// Nodes on a circle, or behind one, still have open predecessors. Walking back from any of them
// ends on the circle.
std::vector<int> OrderGraph::trains_in_circle(const std::vector<int>& nodes) const {
  const auto open = [&](int node) { return node >= 0 && node_[at(node)].degree > 0; };
  int node = *std::find_if(nodes.begin(), nodes.end(), open);
  const auto back = [&](int from) {
    const int other = waits_for(from);
    return open(other) ? other : from - 1;
  };
  for (std::size_t k = 0; k < nodes.size(); ++k) node = back(node);
  std::vector<int> trains;
  const int begin = node;
  do {
    if (std::find(trains.begin(), trains.end(), train_of(node)) == trains.end()) {
      trains.push_back(train_of(node));
    }
    node = back(node);
  } while (node != begin);
  return trains;
}

// Moves let the ranks drift away from the clock, and later repairs get longer. Time order, with
// ties in the old order, is also a topological order.
void OrderGraph::sort_by_time() {
  unsorted_ = 0;
  queue_.clear();
  for (int i = 0; i < num_trains(); ++i) {
    for (int node = first(i); node <= last(i); ++node) queue_.push_back(node);
  }
  std::sort(queue_.begin(), queue_.end(), [&](int a, int b) {
    const Node& x = node_[at(a)];
    const Node& y = node_[at(b)];
    return x.time != y.time ? x.time < y.time : x.rank < y.rank;
  });
  next_tie_ = 0;
  for (const int node : queue_) {
    node_[at(node)].rank = (static_cast<std::int64_t>(time(node)) << kTieBits) + ++next_tie_;
  }
  queue_.clear();
}

}  // namespace rail_recovery
