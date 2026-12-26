// safe_mix.cpp
//
// Purpose:
//   Implement the safe-mix repair.
//
// Inputs:
//   A wish plan that may clash and the safe plan that never does.
//
// Outputs:
//   A clash-free plan, or nothing when the time ran out.
//
// Example:
//   std::optional<std::vector<Path>> plan = mix.run(late_timetable, random, 0.5);

#include "rail_recovery/recovery/safe_mix.hpp"

#include <algorithm>
#include <chrono>
#include <set>
#include <stdexcept>
#include <utility>

#include "rail_recovery/recovery/recovery_types.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

}  // namespace

std::vector<int> breakdown_walls(int num_cells, const std::vector<PricedTrain>& trains,
                                 int current_time) {
  std::vector<int> walls(static_cast<std::size_t>(num_cells), 0);
  for (const PricedTrain& train : trains) {
    if (train.off_map || train.earliest_move_time <= current_time + 1) continue;
    walls[static_cast<std::size_t>(state_cell(train.start_state))] = train.earliest_move_time;
  }
  return walls;
}

std::vector<int> trains_to_take_out(const std::vector<std::vector<int>>& clashes,
                                    const std::vector<PricedTrain>& trains) {
  std::vector<std::set<int>> left;
  left.reserve(clashes.size());
  for (const std::vector<int>& others : clashes) left.emplace_back(others.begin(), others.end());
  std::vector<int> chosen;
  while (true) {
    int worst = -1;
    const auto rank = [&](int k) {
      const std::size_t i = static_cast<std::size_t>(k);
      return std::make_pair(trains[i].off_map, left[i].size());
    };
    for (int k = 0; k < static_cast<int>(left.size()); ++k) {
      if (left[static_cast<std::size_t>(k)].empty()) continue;
      if (worst < 0 || rank(k) > rank(worst)) worst = k;
    }
    if (worst < 0) return chosen;
    std::set<int>& others = left[static_cast<std::size_t>(worst)];
    for (const int other : others) left[static_cast<std::size_t>(other)].erase(worst);
    others.clear();
    chosen.push_back(worst);
  }
}

SafeMix::SafeMix(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                 const std::vector<Path>& safe_plan, const std::vector<int>* walls,
                 const MixOptions& options)
    : graph_(graph), trains_(trains), safe_plan_(safe_plan), walls_(walls), options_(options) {
  if (safe_plan_.size() != trains_.size()) {
    throw std::invalid_argument("SafeMix: one safe path per train is needed");
  }
}

std::optional<std::vector<Path>> SafeMix::run(std::vector<Path> wish, Random& random,
                                              double max_seconds) {
  const Clock::time_point start = Clock::now();
  if (wish.size() != trains_.size()) {
    throw std::invalid_argument("SafeMix: one wish per train is needed");
  }
  safe_paths_ = pushes_ = searches_ = clashing_pairs_ = 0;
  MixBoard board(graph_, trains_, walls_, options_);
  const int count = static_cast<int>(wish.size());
  std::vector<int> waiting;
  for (int k = 0; k < count; ++k) {
    Path& path = wish[static_cast<std::size_t>(k)];
    if (path.empty()) {
      waiting.push_back(k);
    } else {
      board.put(k, std::move(path));
    }
  }
  // Take out trains until nobody clashes.
  std::vector<std::vector<int>> clashes(wish.size());
  for (int k = 0; k < count; ++k) {
    std::vector<int>& others = clashes[static_cast<std::size_t>(k)];
    others = board.occupancy().clashes(board.plan()[static_cast<std::size_t>(k)], k);
    clashing_pairs_ += static_cast<int>(others.size());
  }
  clashing_pairs_ /= 2;
  for (const int k : trains_to_take_out(clashes, trains_)) {
    board.take_out(k);
    waiting.push_back(k);
  }
  random.shuffle(waiting);
  const bool settled = board.settle(std::move(waiting), safe_plan_, [&] {
    return std::chrono::duration<double>(Clock::now() - start).count() > max_seconds;
  });
  safe_paths_ = board.safe_paths();
  pushes_ = board.pushes();
  searches_ = board.searches();
  if (!settled) return std::nullopt;
  return board.plan();
}

}  // namespace rail_recovery
