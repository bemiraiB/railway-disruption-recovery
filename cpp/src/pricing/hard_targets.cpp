// hard_targets.cpp
//
// Purpose:
//   Implement the hard target rules of adaptive resource pricing.
//
// Inputs:
//   Target cells, clashing agents, paths' arrival times and the price table.
//
// Outputs:
//   Target prices, hard flags and per-cell cost-to-go tables.
//
// Example:
//   hard_targets.after_raise(cell, users, table);

#include "rail_recovery/pricing/hard_targets.hpp"

#include <algorithm>
#include <deque>
#include <functional>
#include <queue>
#include <stdexcept>
#include <utility>

namespace rail_recovery {

HardTargets::HardTargets(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                         double threshold, bool enabled)
    : graph_(graph), trains_(trains), threshold_(threshold), enabled_(enabled) {
  if (!enabled_) return;
  if (!graph.heading_free()) {
    throw std::invalid_argument("HardTargets: agents can only stay at targets on an open grid");
  }
  const std::size_t cells = static_cast<std::size_t>(graph.num_cells());
  owner_.assign(cells, -1);
  hard_.assign(cells, 0);
  arrival_.assign(trains.size(), -1);
  cache_.resize(trains.size());
  from_start_.resize(trains.size());
  for (std::size_t i = 0; i < trains.size(); ++i) {
    owner_[static_cast<std::size_t>(trains[i].target_cell)] = static_cast<int>(i);
    std::vector<int>& steps = from_start_[i];
    steps.assign(cells, kUnreachable);
    const int start = state_cell(trains[i].start_state);
    steps[static_cast<std::size_t>(start)] = 0;
    std::deque<int> frontier{start};
    while (!frontier.empty()) {
      const int cell = frontier.front();
      frontier.pop_front();
      for (const int next : graph.cell_neighbours(cell)) {
        if (steps[static_cast<std::size_t>(next)] != kUnreachable) continue;
        steps[static_cast<std::size_t>(next)] = steps[static_cast<std::size_t>(cell)] + 1;
        frontier.push_back(next);
      }
    }
  }
}

Cost HardTargets::route_length(int agent) const {
  const PricedTrain& train = trains_[static_cast<std::size_t>(agent)];
  return (*train.distances)[static_cast<std::size_t>(train.start_state)] * kCostUnit;
}

void HardTargets::after_raise(int cell, const std::vector<int>& users, PriceTable& table) {
  if (!enabled_ || threshold_ < 0) return;
  const Cost price = table.target_price(cell);
  if (static_cast<double>(price) < threshold_ * static_cast<double>(kCostUnit)) return;
  const int holder = owner(cell);
  Cost largest = 0;
  for (const int agent : users) {
    if (agent != holder) largest = std::max(largest, route_length(agent) - route_length(holder));
  }
  table.set_target_price(cell, std::max(largest, price));
  hard_[static_cast<std::size_t>(cell)] = 1;
}

void HardTargets::path_set(int agent, int arrival_time) {
  if (enabled_) arrival_[static_cast<std::size_t>(agent)] = arrival_time;
}

void HardTargets::path_removed(int agent) {
  if (!enabled_) return;
  hard_[static_cast<std::size_t>(trains_[static_cast<std::size_t>(agent)].target_cell)] = 0;
}

const std::vector<Cost>& HardTargets::heuristic(int agent, int cell, const PriceTable& table) {
  CachedHeuristic& cached = cache_[static_cast<std::size_t>(agent)];
  if (cached.cell != cell) {
    compute_heuristic(agent, table, cached.values);
    cached.cell = cell;
  }
  return cached.values;
}

void HardTargets::compute_heuristic(int agent, const PriceTable& table,
                                    std::vector<Cost>& values) const {
  values.assign(static_cast<std::size_t>(graph_.num_cells()), kInfiniteCost);
  const std::vector<int>& steps = from_start_[static_cast<std::size_t>(agent)];
  const PricedTrain& train = trains_[static_cast<std::size_t>(agent)];
  using Entry = std::pair<Cost, int>;
  std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
  values[static_cast<std::size_t>(train.target_cell)] = 0;
  open.push({0, train.target_cell});
  while (!open.empty()) {
    const auto [cost, cell] = open.top();
    open.pop();
    if (cost > values[static_cast<std::size_t>(cell)]) continue;
    Cost enter = kCostUnit;  // cost of stepping into `cell` on the way to the target
    if (is_hard(cell)) {
      int held_from = table.target_time(cell);
      if (held_from < 0) held_from = arrival_[static_cast<std::size_t>(owner(cell))];
      const int earliest = train.start_time + steps[static_cast<std::size_t>(cell)];
      if (earliest > held_from) enter += table.target_price(cell);
    }
    for (const int previous : graph_.cell_neighbours(cell)) {
      const Cost next_cost = cost + enter;
      if (next_cost < values[static_cast<std::size_t>(previous)]) {
        values[static_cast<std::size_t>(previous)] = next_cost;
        open.push({next_cost, previous});
      }
    }
  }
}

}  // namespace rail_recovery
