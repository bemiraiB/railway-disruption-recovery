// order_graph_store.cpp
//
// Purpose:
//   Undo changes, keep the best plan, turn it into Paths, look up gaps, and compare the graph
//   with a full recalculation.
//
// Inputs:
//   The state of an OrderGraph.
//
// Outputs:
//   Paths of the best plan; std::logic_error from check() when something is wrong.
//
// Example:
//   graph.commit();
//   std::vector<Path> paths = graph.best_paths();

#include <algorithm>
#include <stdexcept>
#include <string>

#include "rail_recovery/ordering/order_graph.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {
namespace {
constexpr int kSortEvery = 300;
}  // namespace

int OrderGraph::node_of(const int* where) const {
  const auto offset =
      reinterpret_cast<std::uintptr_t>(where) - reinterpret_cast<std::uintptr_t>(node_.data());
  const std::size_t node = offset / sizeof(Node);
  return node < node_.size() ? static_cast<int>(node) : kNone;
}

void OrderGraph::undo(const Mark& mark) {
  while (log_.size() > mark.log_size) {
    *log_.back().where = log_.back().old;
    log_.pop_back();
  }
  while (rank_log_.size() > mark.rank_log_size) {
    node_[at(rank_log_.back().node)].rank = rank_log_.back().old;
    rank_log_.pop_back();
  }
  total_ = mark.total;
  touched_.clear();
}

std::vector<int> OrderGraph::trains_made_later() const {
  std::vector<int> trains;
  for (const Change& change : log_) {
    const int node = node_of(change.where);
    if (node < 0 || change.where != &node_[at(node)].time) continue;
    const int train = train_of(node);
    if (node == last(train) && time(node) > change.old &&
        std::find(trains.begin(), trains.end(), train) == trains.end()) {
      trains.push_back(train);
    }
  }
  return trains;
}

void OrderGraph::commit() {
  for (const Change& change : log_) {
    const int node = node_of(change.where);
    if (node >= 0) changed_.push_back(node);
  }
  log_.clear();
  rank_log_.clear();
  if (total_ < best_total_) {
    const auto copy = [&](std::size_t n) { best_[n] = {node_[n].state, node_[n].time}; };
    if (best_.empty() || changed_.size() > node_.size()) {
      best_.resize(node_.size());
      for (std::size_t n = 0; n < node_.size(); ++n) copy(n);
    } else {
      for (const int node : changed_) copy(at(node));
    }
    best_length_ = length_;
    best_total_ = total_;
    changed_.clear();
  } else if (changed_.size() > 4 * node_.size()) {
    std::sort(changed_.begin(), changed_.end());
    changed_.erase(std::unique(changed_.begin(), changed_.end()), changed_.end());
  }
  if (++unsorted_ >= kSortEvery) sort_by_time();
}

int OrderGraph::last_gone(int cell, int time, int near) {
  const auto gone = [&](int use) { return this->time(use + 1) <= time; };
  int& hint = hint_[at(cell)];
  const auto usable = [&](int node) {
    return node >= 0 && in_route(node) && this->cell(node) == cell;
  };
  int use = usable(near) ? near : usable(hint) ? hint : head_[at(cell)];
  if (use < 0) return kNone;
  if (gone(use)) {
    for (int next = node_[at(use)].behind; next >= 0 && gone(next); next = node_[at(use)].behind) {
      use = next;
    }
  } else {
    while (use >= 0 && !gone(use)) use = node_[at(use)].before;
  }
  if (use >= 0) hint = use;
  return use;
}

std::vector<Path> OrderGraph::best_paths() const {
  std::vector<Path> paths(base_.size());
  for (std::size_t i = 0; i < paths.size(); ++i) {
    const BestNode* step = &best_[at(base_[i])];
    // A train that waits off the map has no state in its first node.
    const int from = step[0].state >= 0 ? 0 : 1;
    paths[i].start_time = step[from].time;
    for (int k = from; k + 1 < best_length_[i]; ++k) {
      paths[i].states.insert(paths[i].states.end(), at(step[k + 1].time - step[k].time),
                             step[k].state);
    }
  }
  return paths;
}

void OrderGraph::check() const {
  const auto fail = [](const std::string& what) {
    throw std::logic_error("OrderGraph self-check: " + what);
  };
  long long sum = 0;
  for (int i = 0; i < num_trains(); ++i) sum += delay(i);
  if (sum != total_) fail("total delay");
  int linked = 0;
  for (std::size_t c = 0; c < head_.size(); ++c) {
    int previous = kNone;
    for (int use = head_[c]; use >= 0; previous = use, use = node_[at(use)].behind) {
      ++linked;
      if (cell(use) != static_cast<int>(c) || !in_route(use)) fail("a use in the wrong cell");
      if (node_[at(use)].before != previous) fail("links");
      if (previous < 0 || train_of(previous) == train_of(use)) continue;
      if (node_[at(previous + 1)].rank >= node_[at(use)].rank) fail("order");
      if (time(previous + 1) > time(use)) fail("clash");
    }
  }
  for (int node = 0; node < static_cast<int>(node_.size()); ++node) {
    if (!in_route(node)) continue;
    if (cell(node) >= 0) --linked;
    if (earliest(node) != time(node)) fail("time");
    if (node != last(train_of(node)) && node_[at(node)].rank >= node_[at(node + 1)].rank) {
      fail("order of a route");
    }
  }
  if (linked != 0) fail("a use is not linked");
}

}  // namespace rail_recovery
