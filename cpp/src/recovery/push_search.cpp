// push_search.cpp
//
// Purpose:
//   Implement the search for the earliest route that runs into at most one train.
//
// Inputs:
//   The grid of who stands where, one train, protected trains and banned clashes.
//
// Outputs:
//   A PushRoute.
//
// Example:
//   PushRoute route = search.find(train, is_protected, bans, limit);

#include "rail_recovery/recovery/push_search.hpp"

#include <algorithm>
#include <stdexcept>

namespace rail_recovery {

PushSearch::PushSearch(const RailGraph& graph, const std::vector<int>* walls, int first_time,
                       int horizon)
    : graph_(graph),
      walls_(walls),
      first_time_(first_time),
      horizon_(horizon),
      grid_(static_cast<std::size_t>(graph.num_cells())) {}

void PushSearch::put(int train, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    std::vector<int>& line = grid_[static_cast<std::size_t>(state_cell(path.states[k]))];
    const std::size_t t = static_cast<std::size_t>(path.start_time - first_time_) + k;
    if (t >= line.size()) line.resize(t + 1, -1);
    if (line[t] >= 0) throw std::logic_error("PushSearch: two trains in one place");
    line[t] = train;
  }
}

void PushSearch::take_out(const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    grid_[static_cast<std::size_t>(state_cell(path.states[k]))]
         [static_cast<std::size_t>(path.start_time - first_time_) + k] = -1;
  }
}

bool PushSearch::may_meet(int other, int cell, int time, int& met) const {
  if (met >= 0 && other != met) return false;
  if ((*protected_)[static_cast<std::size_t>(other)]) return false;
  for (const PushBan& ban : *bans_) {
    if (ban.train == other && (ban.cell < 0 || ban.cell == cell) && time >= ban.first &&
        time <= ban.last) {
      return false;
    }
  }
  met = other;
  return true;
}

bool PushSearch::may_be_on(int cell, int time, int& met) const {
  const int other = on(cell, time);
  return other < 0 || may_meet(other, cell, time, met);
}

bool PushSearch::may_step(int from, int to, int time, int& met) const {
  if (!may_be_on(to, time, met)) return false;
  if (from < 0) return true;
  const int other = on(to, time - 1);
  // A swap has no single cell, so only bans for all cells apply to it.
  return other < 0 || on(from, time) != other || may_meet(other, -2, time, met);
}

int PushSearch::end_of_stay(int cell, int time, int met) const {
  const int last = std::min(horizon_ + 1, first_time_ + static_cast<int>(
                                              grid_[static_cast<std::size_t>(cell)].size()));
  for (int t = time + 1; t < last; ++t) {
    int now = met;
    if (!may_be_on(cell, t, now) || now != met) return t;
  }
  return horizon_ + 1;
}

int PushSearch::to_go(int state, int time) const {
  const int earliest = train_->earliest_move_time;
  if (state < 0) {
    return std::max(time + 1, earliest) - time +
           (*train_->distances)[static_cast<std::size_t>(train_->start_state)];
  }
  const int distance = (*train_->distances)[static_cast<std::size_t>(state)];
  return distance == 0 ? 0 : std::max(time, earliest - 1) + distance - time;
}

void PushSearch::enqueue(const Entry& entry) {
  open_.push_back(entry);
  std::push_heap(open_.begin(), open_.end());
}

void PushSearch::push_node(const Node& node) {
  const int f = node.time + to_go(node.state, node.time);
  if (f >= limit_) return;
  if (node.met >= 0 && node.state >= 0 && on(state_cell(node.state), node.time) < 0) {
    // A node that has met nobody and can wait here until now is at least as good.
    const auto free = earliest_.find(
        key(node.state, -1, end_of_stay(state_cell(node.state), node.time, -1)));
    if (free != earliest_.end() && free->second <= node.time) return;
  }
  const auto [it, is_new] = earliest_.emplace(key(node.state, node.met, node.end), node.time);
  if (!is_new) {
    if (it->second <= node.time) return;
    it->second = node.time;
  }
  nodes_.push_back(node);
  enqueue({f, node.met >= 0, node.time, static_cast<int>(nodes_.size()) - 1});
}

void PushSearch::push_arrivals(Pending arrivals) {
  const Node from = nodes_[static_cast<std::size_t>(arrivals.from)];
  const int cell = state_cell(arrivals.to);
  const int from_cell = from.state < 0 ? -1 : state_cell(from.state);
  if (walls_ != nullptr) {
    arrivals.time = std::max(arrivals.time, (*walls_)[static_cast<std::size_t>(cell)]);
  }
  const int last = std::min(from.end, horizon_);
  for (int time = arrivals.time; time <= last; ++time) {
    int met = from.met;
    if (!may_step(from_cell, cell, time, met)) continue;
    // Later arrivals in the same interval are useless.
    if (met == arrivals.last_met && time < arrivals.last_end) continue;
    const int end = end_of_stay(cell, time, met);
    push_node({arrivals.to, time, end, met, arrivals.from});
    // The next interval can wait its turn in the queue.
    const int next = met == from.met ? std::max(time + 1, end) : time + 1;
    if (next <= last) {
      const int f = next + to_go(arrivals.to, next);
      if (f >= limit_) return;
      pending_.push_back({arrivals.from, arrivals.to, next, met, end});
      enqueue({f, from.met >= 0, next, ~(static_cast<int>(pending_.size()) - 1)});
    }
    return;
  }
}

PushRoute PushSearch::find(const PricedTrain& train, const std::vector<char>& is_protected,
                           const std::vector<PushBan>& bans, int limit) {
  train_ = &train;
  protected_ = &is_protected;
  bans_ = &bans;
  limit_ = limit;
  nodes_.clear();
  pending_.clear();
  open_.clear();
  earliest_.clear();
  PushRoute route;
  if ((*train.distances)[static_cast<std::size_t>(train.start_state)] == kUnreachable) return route;
  int met = -1;
  if (train.off_map) {
    push_node({-1, train.start_time, horizon_ + 1, met, -1});
  } else {
    const int cell = state_cell(train.start_state);
    if (!may_be_on(cell, train.start_time, met)) return route;
    push_node({train.start_state, train.start_time, end_of_stay(cell, train.start_time, met), met, -1});
  }
  int goal = -1;
  while (!open_.empty()) {
    std::pop_heap(open_.begin(), open_.end());
    const Entry entry = open_.back();
    open_.pop_back();
    if (entry.index < 0) {
      push_arrivals(pending_[static_cast<std::size_t>(~entry.index)]);
      continue;
    }
    const Node node = nodes_[static_cast<std::size_t>(entry.index)];
    if (node.state >= 0 && state_cell(node.state) == train.target_cell) {
      goal = entry.index;
      break;
    }
    if (earliest_[key(node.state, node.met, node.end)] < node.time) continue;
    const int first = std::max(node.time + 1, train.earliest_move_time);
    if (node.state < 0) {
      push_arrivals({entry.index, train.start_state, first, -2, 0});
      continue;
    }
    for (const int next : graph_.successors(node.state)) {
      if ((*train.distances)[static_cast<std::size_t>(next)] == kUnreachable) continue;
      push_arrivals({entry.index, next, first, -2, 0});
    }
    // Stay although a train comes: from then on that is the train it has met.
    int now = node.met;
    const int cell = state_cell(node.state);
    if (node.end <= horizon_ && may_be_on(cell, node.end, now)) {
      push_node({node.state, node.end, end_of_stay(cell, node.end, now), now, entry.index});
    }
  }
  if (goal < 0) return route;
  route.met = nodes_[static_cast<std::size_t>(goal)].met;
  int leave = -1;
  for (int i = goal; i >= 0; i = nodes_[static_cast<std::size_t>(i)].parent) {
    const Node& node = nodes_[static_cast<std::size_t>(i)];
    if (node.state < 0) break;
    const int stay = leave < 0 ? 1 : leave - node.time;
    route.path.states.insert(route.path.states.end(), static_cast<std::size_t>(stay), node.state);
    route.path.start_time = leave = node.time;
  }
  std::reverse(route.path.states.begin(), route.path.states.end());
  int from = -1;
  for (std::size_t k = 0; route.met >= 0 && k < route.path.states.size(); ++k) {
    const int cell = state_cell(route.path.states[k]);
    const int time = route.path.start_time + static_cast<int>(k);
    const bool same_cell = on(cell, time) >= 0;
    if (same_cell || (from >= 0 && from != cell && on(cell, time - 1) >= 0 &&
                      on(cell, time - 1) == on(from, time))) {
      route.clash_cell = same_cell ? cell : -1;
      route.clash_time = time;
      break;
    }
    from = cell;
  }
  return route;
}

}  // namespace rail_recovery
