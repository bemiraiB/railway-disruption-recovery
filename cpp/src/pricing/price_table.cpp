// price_table.cpp
//
// Purpose:
//   Implement the usage counts, prices and overload set of adaptive resource
//   pricing.
//
// Inputs:
//   Paths, price changes and queries by cell, link and time.
//
// Outputs:
//   Costs for the priced search and overloaded resources for the pricing loop.
//
// Example:
//   table.insert(path);
//   if (table.num_overloaded() > 0) table.raise(table.overloaded(0), kCostUnit);

#include "rail_recovery/pricing/price_table.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace rail_recovery {
namespace {

Cost scaled(Cost value, double factor) {
  const double result = static_cast<double>(value) * factor;
  return static_cast<Cost>(std::llround(std::min(result, static_cast<double>(kMaxPrice))));
}

}  // namespace

PriceTable::PriceTable(const RailGraph& graph, int first_time, Cost base_price,
                       bool stay_at_target)
    : first_time_(first_time),
      base_(base_price),
      stay_at_target_(stay_at_target),
      vertices_(static_cast<std::size_t>(graph.num_cells())),
      edges_(static_cast<std::size_t>(graph.num_cells()) * 3),
      target_time_(static_cast<std::size_t>(graph.num_cells()), -1),
      later_visits_(static_cast<std::size_t>(graph.num_cells()), 0),
      target_price_(static_cast<std::size_t>(graph.num_cells()), 0) {}

std::uint64_t PriceTable::key(const Resource& resource) {
  return (static_cast<std::uint64_t>(resource.id) << 32) |
         (static_cast<std::uint64_t>(resource.time) << 2) |
         static_cast<std::uint64_t>(resource.type);
}

void PriceTable::mark(const Resource& resource) {
  if (position_.emplace(key(resource), overloaded_.size()).second) {
    overloaded_.push_back(resource);
  }
}

void PriceTable::unmark(const Resource& resource) {
  const auto it = position_.find(key(resource));
  if (it == position_.end()) return;
  const std::size_t index = it->second;
  position_.erase(it);
  if (index + 1 != overloaded_.size()) {
    overloaded_[index] = overloaded_.back();
    position_[key(overloaded_[index])] = index;
  }
  overloaded_.pop_back();
}

void PriceTable::add_user(ResourceType type, int id, int time) {
  Line& line = (type == ResourceType::kVertex ? vertices_ : edges_)[static_cast<std::size_t>(id)];
  const std::size_t t = static_cast<std::size_t>(time - first_time_);
  if (t >= line.users.size()) line.users.resize(t + 1, 0);
  if (++line.users[t] == 2) mark({type, id, time});
}

void PriceTable::drop_user(ResourceType type, int id, int time) {
  Line& line = (type == ResourceType::kVertex ? vertices_ : edges_)[static_cast<std::size_t>(id)];
  const std::size_t t = static_cast<std::size_t>(time - first_time_);
  if (t >= line.users.size() || line.users[t] == 0) {
    throw std::logic_error("PriceTable: erasing a path that was not inserted");
  }
  if (--line.users[t] == 1) unmark({type, id, time});
}

void PriceTable::later_visits_changed(int cell, int change) {
  int& visits = later_visits_[static_cast<std::size_t>(cell)];
  const bool was_overloaded = visits > 0;
  visits += change;
  const Resource target{ResourceType::kTarget, cell, 0};
  if (!was_overloaded && visits > 0) mark(target);
  if (was_overloaded && visits == 0) unmark(target);
}

void PriceTable::insert(const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    const int cell = state_cell(path.states[k]);
    add_user(ResourceType::kVertex, cell, time);
    if (k > 0) {
      add_user(ResourceType::kEdge, edge_id(state_cell(path.states[k - 1]), cell), time);
    }
    if (stay_at_target_) {
      const int arrival = target_time_[static_cast<std::size_t>(cell)];
      if (arrival >= 0 && time > arrival) later_visits_changed(cell, 1);
    }
  }
  if (!stay_at_target_ || path.empty()) return;
  const int goal = state_cell(path.states.back());
  const int arrival = path.arrival_time();
  target_time_[static_cast<std::size_t>(goal)] = arrival;
  const Line& line = vertices_[static_cast<std::size_t>(goal)];
  int visits = 0;
  for (std::size_t t = static_cast<std::size_t>(arrival - first_time_) + 1; t < line.users.size();
       ++t) {
    visits += line.users[t];
  }
  if (visits > 0) later_visits_changed(goal, visits);
}

void PriceTable::erase(const Path& path) {
  if (stay_at_target_ && !path.empty()) {
    const int goal = state_cell(path.states.back());
    const int visits = later_visits_[static_cast<std::size_t>(goal)];
    if (visits > 0) later_visits_changed(goal, -visits);
    target_time_[static_cast<std::size_t>(goal)] = -1;
  }
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    const int cell = state_cell(path.states[k]);
    drop_user(ResourceType::kVertex, cell, time);
    if (k > 0) {
      drop_user(ResourceType::kEdge, edge_id(state_cell(path.states[k - 1]), cell), time);
    }
    if (stay_at_target_) {
      const int arrival = target_time_[static_cast<std::size_t>(cell)];
      if (arrival >= 0 && time > arrival) later_visits_changed(cell, -1);
    }
  }
}

int PriceTable::next_use(int cell, int time) const {
  int next = std::numeric_limits<int>::max();
  if (stay_at_target_ && target_time_[static_cast<std::size_t>(cell)] >= 0) {
    next = std::max(time, target_time_[static_cast<std::size_t>(cell)]) + 1;
  }
  const std::vector<std::uint16_t>& users = vertices_[static_cast<std::size_t>(cell)].users;
  for (std::size_t t = static_cast<std::size_t>(time + 1 - first_time_); t < users.size(); ++t) {
    if (users[t] != 0) return std::min(next, static_cast<int>(t) + first_time_);
  }
  return next;
}

Cost PriceTable::hold_cost(int cell, int time) const {
  if (!stay_at_target_) return 0;
  const Line& line = vertices_[static_cast<std::size_t>(cell)];
  Cost visits = 0;
  for (std::size_t t = static_cast<std::size_t>(time - first_time_) + 1; t < line.users.size();
       ++t) {
    visits += line.users[t];
  }
  return visits * (base_ + target_price_[static_cast<std::size_t>(cell)]);
}

void PriceTable::raise(const Resource& resource, Cost amount) {
  if (resource.type == ResourceType::kTarget) {
    set_target_price(resource.id, target_price(resource.id) + amount);
    return;
  }
  Line& line = (resource.type == ResourceType::kVertex
                    ? vertices_
                    : edges_)[static_cast<std::size_t>(resource.id)];
  const std::size_t t = static_cast<std::size_t>(resource.time - first_time_);
  if (t >= line.price.size()) line.price.resize(t + 1, 0);
  line.price[t] = std::min(line.price[t] + amount, kMaxPrice);
}

void PriceTable::set_target_price(int cell, Cost price) {
  target_price_[static_cast<std::size_t>(cell)] = std::min(price, kMaxPrice);
}

void PriceTable::scale(double factor) {
  base_ = scaled(base_, factor);
  for (std::vector<Line>* lines : {&vertices_, &edges_}) {
    for (Line& line : *lines) {
      for (Cost& price : line.price) price = scaled(price, factor);
    }
  }
  for (Cost& price : target_price_) price = scaled(price, factor);
}

}  // namespace rail_recovery
