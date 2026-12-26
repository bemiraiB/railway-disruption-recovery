// interval_search.cpp
//
// Purpose:
//   Implement the priced search on price-free waiting intervals.
//
// Inputs:
//   A PricedTrain, the prices and an optional heuristic.
//
// Outputs:
//   The cheapest Path, or an empty Path when the target is out of reach.
//
// Example:
//   Path path = search.find(train);

#include "rail_recovery/pricing/interval_search.hpp"

#include <algorithm>
#include <stdexcept>

namespace rail_recovery {

IntervalSearch::IntervalSearch(const RailGraph& graph, const PriceTable& prices, int horizon)
    : graph_(graph),
      prices_(prices),
      horizon_(horizon),
      merge_headings_(graph.heading_free()),
      slots_(1U << 14U) {}

std::uint64_t IntervalSearch::key(int state, int interval_end) const {
  const int merged = merge_headings_ && state >= 0 ? encode_state(state_cell(state), 0) : state;
  return (static_cast<std::uint64_t>(merged + 1) << 32) |
         static_cast<std::uint32_t>(interval_end);
}

std::size_t IntervalSearch::find_slot(std::uint64_t key) const {
  const std::size_t mask = slots_.size() - 1;
  const std::uint64_t mixed = key * 0x9E3779B97F4A7C15ULL;
  std::size_t index = static_cast<std::size_t>(mixed ^ (mixed >> 32)) & mask;
  while (slots_[index].stamp == stamp_ && slots_[index].key != key) index = (index + 1) & mask;
  return index;
}

IntervalSearch::Slot& IntervalSearch::claim_slot(std::uint64_t key) {
  std::size_t index = find_slot(key);
  if (slots_[index].stamp == stamp_) return slots_[index];
  if (++used_ * 2 > slots_.size()) {
    std::vector<Slot> old(slots_.size() * 2);
    old.swap(slots_);
    for (const Slot& slot : old) {
      if (slot.stamp == stamp_) slots_[find_slot(slot.key)] = slot;
    }
    index = find_slot(key);
  }
  slots_[index] = {key, stamp_, -1};
  return slots_[index];
}

bool IntervalSearch::dominated(const Slot& slot, int time, Cost paid) const {
  for (int i = slot.head; i >= 0; i = kept_[static_cast<std::size_t>(i)].next) {
    const Kept& other = kept_[static_cast<std::size_t>(i)];
    if (other.time <= time && other.paid <= paid) return true;
  }
  return false;
}

Cost IntervalSearch::to_go(int state, int time) const {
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

int IntervalSearch::next_priced_time(int state, int time) const {
  if (state == kOffMap) return horizon_ + 1;
  int next = std::min(horizon_ + 1, prices_.next_use(state_cell(state), time));
  if (sections_ != nullptr) {
    next = std::min(next, sections_->next_meeting(train_->index, state, time));
  }
  return next;
}

Cost IntervalSearch::step_cost(int from, int to, int time) const {
  Cost cost = from == kOffMap
                  ? prices_.entry_cost(state_cell(to), time)
                  : prices_.move_cost(state_cell(from), state_cell(to), time);
  if (sections_ != nullptr) cost += sections_->meeting_cost(train_->index, from, to, time);
  return cost;
}

bool IntervalSearch::outdated(const Node& node) const {
  const Slot& slot = slots_[find_slot(key(node.state, node.interval_end))];
  for (int i = slot.head; i >= 0; i = kept_[static_cast<std::size_t>(i)].next) {
    const Kept& other = kept_[static_cast<std::size_t>(i)];
    if (other.time == node.time && other.paid == node.paid) return false;
  }
  return true;
}

void IntervalSearch::enqueue(const QueueEntry& entry) {
  open_.push_back(entry);
  std::push_heap(open_.begin(), open_.end(), QueueOrder{});
}

void IntervalSearch::push(int state, int time, int interval_end, int parent, Cost paid) {
  const Cost f = bound(state, time, paid);
  if (f >= best_) return;
  Slot& slot = claim_slot(key(state, interval_end));
  if (dominated(slot, time, paid)) return;
  // Entries the new one makes useless leave the list; their nodes are skipped when popped.
  int* link = &slot.head;
  while (*link >= 0) {
    Kept& other = kept_[static_cast<std::size_t>(*link)];
    if (time <= other.time && paid <= other.paid) {
      *link = other.next;
    } else {
      link = &other.next;
    }
  }
  const int first = slot.head;
  slot.head = static_cast<int>(kept_.size());
  kept_.push_back({time, paid, first});
  nodes_.push_back({state, time, parent, interval_end, paid});
  enqueue({f, time, static_cast<int>(nodes_.size()) - 1});
}

void IntervalSearch::push_arrivals(Pending arrivals, Cost limit) {
  const Node from = nodes_[static_cast<std::size_t>(arrivals.from)];
  const int to = arrivals.to;
  Cost cheapest = kInfiniteCost;  // least price paid to arrive in the current interval
  int interval_end = -1;
  if (open_from_ != nullptr) {
    arrivals.time = std::max(arrivals.time, (*open_from_)[static_cast<std::size_t>(state_cell(to))]);
  }
  for (int time = arrivals.time; time <= arrivals.last; ++time) {
    if (time >= interval_end) {
      // The bound never falls with time, so later intervals can wait their turn.
      const Cost f = bound(to, time, from.paid);
      if (f >= best_) return;
      if (f > limit) {
        arrivals.time = time;
        pending_.push_back(arrivals);
        enqueue({f, time, ~(static_cast<int>(pending_.size()) - 1)});
        return;
      }
      interval_end = next_priced_time(to, time);
      cheapest = kInfiniteCost;
    }
    const Cost cost = step_cost(from.state, to, time);
    if (cost < cheapest && !(forbid_clashes_ && cost > 0)) {
      cheapest = cost;
      push(to, time, interval_end, arrivals.from, from.paid + cost);
    }
    if (cheapest == 0) time = interval_end - 1;  // waiting there is free: skip to its end
  }
}

void IntervalSearch::expand(int index, Cost f) {
  const Node node = nodes_[static_cast<std::size_t>(index)];
  ++expansions_;
  if (node.state != kOffMap && state_cell(node.state) == train_->target_cell) {
    const Cost total = (node.time - train_->start_time) * kCostUnit + node.paid +
                       prices_.hold_cost(train_->target_cell, node.time);
    if (total < best_) {
      best_ = total;
      goal_ = index;
    }
  }
  // Leave for a neighbour at any time while waiting is free (up to interval_end) ...
  const int first = std::max(node.time + 1, train_->earliest_move_time);
  const int last = std::min(node.interval_end, horizon_);
  if (node.state == kOffMap) {
    push_arrivals({index, train_->start_state, first, last}, f);
    return;
  }
  for (const int next : graph_.successors(node.state)) {
    if ((*train_->distances)[static_cast<std::size_t>(next)] == kUnreachable) continue;
    push_arrivals({index, next, first, last}, f);
  }
  // ... or pay to stay through the first priced time step.
  if (node.interval_end <= horizon_ && !forbid_clashes_) {
    push(node.state, node.interval_end, next_priced_time(node.state, node.interval_end), index,
         node.paid + step_cost(node.state, node.state, node.interval_end));
  }
}

Path IntervalSearch::path_to(int node) const {
  Path path;
  int leave = -1;  // time at which the later node on the path was entered
  for (int i = node; i >= 0; i = nodes_[static_cast<std::size_t>(i)].parent) {
    const Node& current = nodes_[static_cast<std::size_t>(i)];
    if (current.state == kOffMap) break;
    const int stay = leave < 0 ? 1 : leave - current.time;
    path.states.insert(path.states.end(), static_cast<std::size_t>(stay), current.state);
    path.start_time = current.time;
    leave = current.time;
  }
  std::reverse(path.states.begin(), path.states.end());
  return path;
}

Path IntervalSearch::find(const PricedTrain& train, const std::vector<Cost>* heuristic,
                          Cost limit) {
  if (train.distances == nullptr) {
    throw std::invalid_argument("IntervalSearch: distances must be provided");
  }
  train_ = &train;
  heuristic_ = heuristic;
  best_ = limit;
  last_cost_ = kInfiniteCost;
  goal_ = -1;
  nodes_.clear();
  pending_.clear();
  open_.clear();
  kept_.clear();
  used_ = 0;
  if (++stamp_ == 0) {
    std::fill(slots_.begin(), slots_.end(), Slot{});
    stamp_ = 1;
  }
  const std::vector<int>& distances = *train.distances;
  if (distances[static_cast<std::size_t>(train.start_state)] == kUnreachable) return Path{};
  const int origin = train.off_map ? kOffMap : train.start_state;
  push(origin, train.start_time, next_priced_time(origin, train.start_time), -1, 0);
  while (!open_.empty()) {
    const QueueEntry entry = open_.front();
    if (entry.f >= best_) break;
    std::pop_heap(open_.begin(), open_.end(), QueueOrder{});
    open_.pop_back();
    if (entry.node < 0) {
      push_arrivals(pending_[static_cast<std::size_t>(~entry.node)], entry.f);
    } else if (!outdated(nodes_[static_cast<std::size_t>(entry.node)])) {
      expand(entry.node, entry.f);
    }
  }
  if (goal_ >= 0) last_cost_ = best_;
  return path_to(goal_);
}

}  // namespace rail_recovery
