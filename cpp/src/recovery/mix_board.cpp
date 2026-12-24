// mix_board.cpp
//
// Purpose:
//   Implement the working plan of safe-mix.
//
// Inputs:
//   Paths to put on the board, waiting trains and a safe plan.
//
// Outputs:
//   A clash-free plan.
//
// Example:
//   bool done = board.settle(waiting, safe_plan, [] { return false; });

#include "rail_recovery/recovery/mix_board.hpp"

#include <cmath>

namespace rail_recovery {
namespace {

// Dearer than any route that avoids the locked trains.
constexpr Cost kLockedCost = kMaxPrice;

}  // namespace

MixBoard::MixBoard(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                   const std::vector<int>* walls, const MixOptions& options)
    : trains_(trains),
      options_(options),
      table_(graph, options.current_time, kCostUnit, /*stay_at_target=*/false),
      occupancy_(graph.num_cells(), options.current_time),
      search_(graph, table_, options.horizon),
      plan_(trains.size()),
      pushes_by_(trains.size(), 0),
      locked_(trains.size(), 0) {
  search_.use_walls(walls);
  set_clash_price(kFewestClashes);
}

void MixBoard::set_clash_price(double steps) {
  const double price = std::round(steps * static_cast<double>(kCostUnit));
  table_.set_base_price(std::max<Cost>(1, static_cast<Cost>(price)));
}

void MixBoard::put(int train, Path path) {
  table_.insert(path);
  occupancy_.insert(train, path);
  plan_[static_cast<std::size_t>(train)] = std::move(path);
}

void MixBoard::take_out(int train) {
  Path& path = plan_[static_cast<std::size_t>(train)];
  table_.erase(path);
  occupancy_.erase(train, path);
  path = Path{};
}

void MixBoard::clear_way(const Path& path, int train, std::vector<int>& waiting) {
  for (const int other : occupancy_.clashes(path, train)) {
    if (locked_[static_cast<std::size_t>(other)]) {
      throw std::logic_error("MixBoard: the safe plan has a clash");
    }
    take_out(other);
    waiting.push_back(other);
    ++pushes_;
  }
}

Path MixBoard::priced_route(int train, int before) {
  search_.forbid_clashes(false);
  const PricedTrain& task = trains_[static_cast<std::size_t>(train)];
  const Cost limit = before < 0 ? kInfiniteCost : (before - task.start_time) * kCostUnit;
  Path path = search_.find(task, nullptr, limit);
  ++searches_;
  if (search_.last_cost() >= kLockedCost) return Path{};
  return path;
}

void MixBoard::price_out(const Path& path, Cost amount) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    const int cell = state_cell(path.states[k]);
    table_.raise({ResourceType::kVertex, cell, time}, amount);
    if (k == 0) continue;
    const int link = table_.edge_id(state_cell(path.states[k - 1]), cell);
    table_.raise({ResourceType::kEdge, link, time}, amount);
  }
}

void MixBoard::lock(int train, const Path& path) {
  price_out(path, kLockedCost);
  locked_[static_cast<std::size_t>(train)] = 1;
  locked_trains_.push_back(train);
  ++safe_paths_;
}

void MixBoard::unlock() {
  for (const int train : locked_trains_) {
    price_out(plan_[static_cast<std::size_t>(train)], -kLockedCost);
    locked_[static_cast<std::size_t>(train)] = 0;
  }
  locked_trains_.clear();
}

void MixBoard::place_next(std::vector<int>& waiting, const std::vector<Path>& safe_plan) {
  // Trains on the map block others where they stand, so they go first.
  auto next = std::find_if(waiting.begin(), waiting.end(), [&](int k) {
    return !trains_[static_cast<std::size_t>(k)].off_map;
  });
  if (next == waiting.end()) next = waiting.begin();
  const int train = *next;
  const std::size_t i = static_cast<std::size_t>(train);
  waiting.erase(next);

  search_.forbid_clashes(true);
  Path path = search_.find(trains_[i]);
  ++searches_;
  if (!path.empty()) {
    put(train, std::move(path));
    return;
  }
  if (pushes_by_[i] < options_.max_pushes) {
    ++pushes_by_[i];
    path = priced_route(train);
  }
  if (path.empty()) {
    path = safe_plan[i];
    lock(train, path);
  }
  clear_way(path, train, waiting);
  put(train, std::move(path));
}

}  // namespace rail_recovery
