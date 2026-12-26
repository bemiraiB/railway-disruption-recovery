// priced_search.cpp
//
// Purpose:
//   Implement FindPath of adaptive resource pricing for trains and robots:
//   A* over (state, time) with prices, and the layered beam search.
//
// Inputs:
//   A PricedTrain, the prices and an optional heuristic.
//
// Outputs:
//   The cheapest Path, or an empty Path when the target is out of reach.
//
// Example:
//   Path path = search.find(train);

#include "rail_recovery/pricing/priced_search.hpp"

#include <algorithm>
#include <queue>
#include <stdexcept>

namespace rail_recovery {
namespace {

struct QueueEntry {
  Cost f;
  Cost g;
  int node;
};

// Lowest f first; among equal f the larger g (as in the authors' program), then the newest.
struct QueueOrder {
  bool operator()(const QueueEntry& a, const QueueEntry& b) const {
    if (a.f != b.f) return a.f > b.f;
    if (a.g != b.g) return a.g < b.g;
    return a.node < b.node;
  }
};

std::uint64_t mix(std::uint64_t x) {
  x *= 0x9E3779B97F4A7C15ULL;
  return x ^ (x >> 32);
}

}  // namespace

PricedSearch::PricedSearch(const RailGraph& graph, const PriceTable& prices, int horizon)
    : graph_(graph),
      prices_(prices),
      horizon_(horizon),
      merge_headings_(graph.heading_free()),
      slots_(1U << 14U) {}

std::uint64_t PricedSearch::key(int state, int time) const {
  const int merged = merge_headings_ && state >= 0 ? encode_state(state_cell(state), 0) : state;
  return (static_cast<std::uint64_t>(merged + 1) << 32) | static_cast<std::uint32_t>(time);
}

std::size_t PricedSearch::find_slot(std::uint64_t key) const {
  const std::size_t mask = slots_.size() - 1;
  std::size_t index = static_cast<std::size_t>(mix(key)) & mask;
  while (slots_[index].stamp == stamp_ && slots_[index].key != key) index = (index + 1) & mask;
  return index;
}

void PricedSearch::grow() {
  std::vector<Slot> old(slots_.size() * 2);
  old.swap(slots_);
  for (const Slot& slot : old) {
    if (slot.stamp == stamp_) slots_[find_slot(slot.key)] = slot;
  }
}

bool PricedSearch::improve(int state, int time, Cost g) {
  const std::uint64_t k = key(state, time);
  std::size_t index = find_slot(k);
  if (slots_[index].stamp == stamp_) {
    if (g >= slots_[index].g) return false;
    slots_[index].g = g;
    return true;
  }
  if (++used_ * 2 > slots_.size()) {
    grow();
    index = find_slot(k);
  }
  slots_[index] = {k, stamp_, g};
  return true;
}

bool PricedSearch::is_current(const Node& node) const {
  return slots_[find_slot(key(node.state, node.time))].g == node.g;
}

Cost PricedSearch::to_go(int state, int time) const {
  const int earliest = train_->earliest_move_time;
  if (state == kOffMap) {
    const int distance = (*train_->distances)[static_cast<std::size_t>(train_->start_state)];
    return (std::max(time + 1, earliest) + distance - time) * kCostUnit;
  }
  if (heuristic_ != nullptr) {
    const Cost value = (*heuristic_)[static_cast<std::size_t>(state_cell(state))];
    if (value < kInfiniteCost) return value;
  }
  const int distance = (*train_->distances)[static_cast<std::size_t>(state)];
  if (distance == 0) return 0;
  return (std::max(time, earliest - 1) + distance - time) * kCostUnit;
}

void PricedSearch::start(const PricedTrain& train, const std::vector<Cost>* heuristic) {
  if (train.distances == nullptr) {
    throw std::invalid_argument("PricedSearch: distances must be provided");
  }
  train_ = &train;
  heuristic_ = heuristic;
  last_cost_ = kInfiniteCost;
  nodes_.clear();
  used_ = 0;
  if (++stamp_ == 0) {  // the stamp wrapped around: forget every old slot
    std::fill(slots_.begin(), slots_.end(), Slot{});
    stamp_ = 1;
  }
  if ((*train.distances)[static_cast<std::size_t>(train.start_state)] == kUnreachable) return;
  const int state = train.off_map ? kOffMap : train.start_state;
  nodes_.push_back({state, train.start_time, -1, 0, to_go(state, train.start_time)});
  improve(state, train.start_time, 0);
}

template <typename Visit>
void PricedSearch::for_each_action(const Node& node, Visit visit) const {
  const int next_time = node.time + 1;
  if (next_time > horizon_) return;
  const auto step = [&](int next, Cost cost) {
    if (sections_ != nullptr) {
      cost += sections_->meeting_cost(train_->index, node.state, next, next_time);
    }
    visit(next, cost);
  };
  const bool may_move = next_time >= train_->earliest_move_time;
  if (node.state == kOffMap) {
    visit(kOffMap, kCostUnit);  // waiting off the map uses no track
    if (may_move) {
      const int entry = train_->start_state;
      step(entry, kCostUnit + prices_.entry_cost(state_cell(entry), next_time));
    }
    return;
  }
  const int cell = state_cell(node.state);
  if (may_move) {
    for (const int next : graph_.successors(node.state)) {
      if ((*train_->distances)[static_cast<std::size_t>(next)] == kUnreachable) continue;
      step(next, kCostUnit + prices_.move_cost(cell, state_cell(next), next_time));
    }
  }
  step(node.state, kCostUnit + prices_.move_cost(cell, cell, next_time));
}

Path PricedSearch::path_to(int node) const {
  Path path;
  for (int i = node; i >= 0 && nodes_[static_cast<std::size_t>(i)].state != kOffMap;
       i = nodes_[static_cast<std::size_t>(i)].parent) {
    path.states.push_back(nodes_[static_cast<std::size_t>(i)].state);
    path.start_time = nodes_[static_cast<std::size_t>(i)].time;
  }
  std::reverse(path.states.begin(), path.states.end());
  return path;
}

Path PricedSearch::find(const PricedTrain& train, const std::vector<Cost>* heuristic) {
  start(train, heuristic);
  if (nodes_.empty()) return Path{};
  std::priority_queue<QueueEntry, std::vector<QueueEntry>, QueueOrder> open;
  open.push({nodes_[0].h, 0, 0});
  Cost best = kInfiniteCost;
  int goal = -1;
  while (!open.empty()) {
    const QueueEntry entry = open.top();
    open.pop();
    if (entry.f >= best) break;
    const Node node = nodes_[static_cast<std::size_t>(entry.node)];
    if (!is_current(node)) continue;  // a cheaper way to this state was found meanwhile
    ++expansions_;
    if (node.state != kOffMap && state_cell(node.state) == train.target_cell) {
      const Cost total = node.g + prices_.hold_cost(train.target_cell, node.time);
      if (total < best) {
        best = total;
        goal = entry.node;
      }
    }
    for_each_action(node, [&](int next, Cost cost) {
      const Cost g = node.g + cost;
      const Cost h = to_go(next, node.time + 1);
      if (g + h >= best || !improve(next, node.time + 1, g)) return;
      nodes_.push_back({next, node.time + 1, entry.node, g, h});
      open.push({g + h, g, static_cast<int>(nodes_.size()) - 1});
    });
  }
  last_cost_ = best;
  return path_to(goal);
}

Path PricedSearch::find_beam(const PricedTrain& train, int width) {
  start(train, nullptr);
  if (nodes_.empty()) return Path{};
  const auto better = [&](int a, int b) {
    const Node& x = nodes_[static_cast<std::size_t>(a)];
    const Node& y = nodes_[static_cast<std::size_t>(b)];
    if (x.g + x.h != y.g + y.h) return x.g + x.h < y.g + y.h;
    return x.g > y.g;
  };
  std::vector<int> layer{0};
  std::vector<int> next_layer;
  Cost best = kInfiniteCost;
  int goal = -1;
  while (!layer.empty()) {
    for (const int i : layer) {
      const Node& node = nodes_[static_cast<std::size_t>(i)];
      if (node.state == kOffMap || state_cell(node.state) != train.target_cell) continue;
      const Cost total = node.g + prices_.hold_cost(train.target_cell, node.time);
      if (total < best) {
        best = total;
        goal = i;
      }
    }
    next_layer.clear();
    for (const int i : layer) {
      const Node node = nodes_[static_cast<std::size_t>(i)];
      ++expansions_;
      for_each_action(node, [&](int next, Cost cost) {
        const Cost g = node.g + cost;
        const Cost h = to_go(next, node.time + 1);
        if (g + h >= best || !improve(next, node.time + 1, g)) return;
        nodes_.push_back({next, node.time + 1, i, g, h});
        next_layer.push_back(static_cast<int>(nodes_.size()) - 1);
      });
    }
    if (static_cast<int>(next_layer.size()) > width) {
      std::nth_element(next_layer.begin(), next_layer.begin() + width, next_layer.end(), better);
      next_layer.resize(static_cast<std::size_t>(width));
    }
    std::sort(next_layer.begin(), next_layer.end(), better);
    layer.swap(next_layer);
  }
  last_cost_ = best;
  return path_to(goal);
}

}  // namespace rail_recovery
