// Who uses each space-time resource, what it costs, and which are overloaded.
//
// Purpose:
//   Hold the paper's usage sets A_S(r) and prices c(r) for vertex, edge and
//   target resources. Unlike ReservationTable it accepts clashing paths. A
//   resource in use costs the base price plus what was added to it; a free
//   one costs nothing. The set of overloaded resources is kept up to date, so
//   one can be drawn at random in constant time.
//
// Inputs:
//   The rail graph, the first time step, the base price and whether agents
//   stay at their targets; then paths to insert or erase and price changes.
//
// Outputs:
//   Costs of a move, of holding a target, and the overloaded resources.
//
// Example:
//   PriceTable table(graph, /*first_time=*/0, kCostUnit, /*stay_at_target=*/false);
//   table.insert(path);
//   Cost extra = table.move_cost(from_cell, to_cell, time);

#pragma once

#include <cstdint>
#include <unordered_map>
#include <vector>

#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class PriceTable {
 public:
  PriceTable(const RailGraph& graph, int first_time, Cost base_price, bool stay_at_target);

  void insert(const Path& path);
  void erase(const Path& path);

  // Price of arriving at `to` at `time` after being at `from` at time - 1: the vertex, the
  // track link (waiting uses the cell's own link, as in the authors' program) and, for
  // staying agents, passing a target whose owner has arrived.
  Cost move_cost(int from, int to, int time) const {
    return use_cost(vertices_[static_cast<std::size_t>(to)], time) +
           use_cost(edges_[static_cast<std::size_t>(edge_id(from, to))], time) +
           pass_cost(to, time);
  }
  // Price of appearing on `cell` at `time` from off the map.
  Cost entry_cost(int cell, int time) const {
    return use_cost(vertices_[static_cast<std::size_t>(cell)], time) + pass_cost(cell, time);
  }
  // Price of staying at the target `cell` from `time` on: one charge per later visit.
  Cost hold_cost(int cell, int time) const;

  // First time after `time` at which being on `cell` costs a price; INT_MAX when never.
  int next_use(int cell, int time) const;

  int edge_id(int a, int b) const {
    if (a == b) return a * 3 + 2;
    const int low = a < b ? a : b;
    return low * 3 + ((a < b ? b - a : a - b) == 1 ? 0 : 1);
  }

  std::size_t num_overloaded() const { return overloaded_.size(); }
  const Resource& overloaded(std::size_t index) const { return overloaded_[index]; }

  void raise(const Resource& resource, Cost amount);
  void scale(double factor);  // every price, the base price included

  // Target resources (staying agents only).
  Cost target_price(int cell) const { return target_price_[static_cast<std::size_t>(cell)]; }
  void set_target_price(int cell, Cost price);
  // Arrival time of the agent holding the cell, or -1 when it has no path now.
  int target_time(int cell) const { return target_time_[static_cast<std::size_t>(cell)]; }
  Cost base_price() const { return base_; }
  void set_base_price(Cost price) { base_ = price; }

 private:
  // Usage and added price of one cell or link over time; index 0 is first_time_.
  struct Line {
    std::vector<std::uint16_t> users;
    std::vector<Cost> price;  // empty until the first raise
  };

  Cost use_cost(const Line& line, int time) const {
    const std::size_t t = static_cast<std::size_t>(time - first_time_);
    if (t >= line.users.size() || line.users[t] == 0) return 0;
    return base_ + (t < line.price.size() ? line.price[t] : 0);
  }
  Cost pass_cost(int cell, int time) const {
    if (!stay_at_target_) return 0;
    const int arrival = target_time_[static_cast<std::size_t>(cell)];
    if (arrival < 0 || time <= arrival) return 0;
    return base_ + target_price_[static_cast<std::size_t>(cell)];
  }

  void add_user(ResourceType type, int id, int time);
  void drop_user(ResourceType type, int id, int time);
  void later_visits_changed(int cell, int change);
  void mark(const Resource& resource);
  void unmark(const Resource& resource);
  static std::uint64_t key(const Resource& resource);

  int first_time_;
  Cost base_;
  bool stay_at_target_;
  std::vector<Line> vertices_;  // by cell
  std::vector<Line> edges_;     // by edge id: 3 per cell (east, south, waiting)
  std::vector<int> target_time_;
  std::vector<int> later_visits_;  // visits to a held target after its owner arrived
  std::vector<Cost> target_price_;
  std::vector<Resource> overloaded_;
  std::unordered_map<std::uint64_t, std::size_t> position_;  // key -> index in overloaded_
};

}  // namespace rail_recovery
