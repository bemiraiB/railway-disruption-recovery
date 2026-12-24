// mix_improver.cpp
//
// Purpose:
//   Implement repeated safe-mix.
//
// Inputs:
//   A clash-free plan and the arrivals worth aiming for.
//
// Outputs:
//   A clash-free plan that is no worse.
//
// Example:
//   improver.run(random, 2.0);

#include "rail_recovery/recovery/mix_improver.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <utility>

namespace rail_recovery {

MixImprover::MixImprover(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                         const std::vector<int>* walls, const MixOptions& options,
                         std::vector<Path> plan, std::vector<int> aims, double lowest_price,
                         double highest_price)
    : trains_(trains),
      board_(graph, trains, walls, options),
      plan_(std::move(plan)),
      aims_(std::move(aims)),
      lowest_price_(lowest_price),
      highest_price_(highest_price) {
  for (std::size_t i = 0; i < trains_.size(); ++i) {
    const PricedTrain& train = trains_[i];
    const int distance = (*train.distances)[static_cast<std::size_t>(train.start_state)];
    // A train off the map needs a step to enter; on the map its first move takes one.
    const int ready = std::max(train.start_time + 1, train.earliest_move_time);
    earliest_.push_back(train.off_map ? ready + distance : ready - 1 + distance);
    aims_[i] = std::max(aims_[i], earliest_[i]);
    board_.put(static_cast<int>(i), plan_[i]);
  }
}

int MixImprover::draw_late_train(Random& random) const {
  std::uint64_t total = 0;
  const auto lateness = [&](std::size_t i) {
    return static_cast<std::uint64_t>(std::max(0, plan_[i].arrival_time() - aims_[i]));
  };
  for (std::size_t i = 0; i < plan_.size(); ++i) total += lateness(i);
  if (total == 0) return -1;
  std::uint64_t ticket = random.below(total);
  for (std::size_t i = 0; i < plan_.size(); ++i) {
    if (ticket < lateness(i)) return static_cast<int>(i);
    ticket -= lateness(i);
  }
  return -1;
}

bool MixImprover::improve(int train, Random& random) {
  const std::size_t first = static_cast<std::size_t>(train);
  // Small prices push many trains for a short route, large ones few for a longer route.
  board_.set_clash_price(lowest_price_ *
                         std::pow(highest_price_ / lowest_price_, random.uniform()));
  board_.take_out(train);
  // A route that arrives later than now, or saves less than its clashes cost, is no use.
  Path route = board_.priced_route(train, plan_[first].arrival_time());
  if (route.empty()) {
    board_.put(train, plan_[first]);
    return false;
  }
  std::vector<int> waiting;
  board_.clear_way(route, train, waiting);
  board_.put(train, std::move(route));
  random.shuffle(waiting);

  // Least possible change of the summed arrival times; the try is lost once it is above 0.
  std::vector<char> touched(plan_.size(), 0);
  touched[first] = 1;
  const auto bound = [&] {
    long long change = 0;
    for (std::size_t i = 0; i < plan_.size(); ++i) {
      const Path& now = board_.plan()[i];
      if (now.empty()) touched[i] = 1;
      if (!touched[i]) continue;
      change += (now.empty() ? earliest_[i] : now.arrival_time()) - plan_[i].arrival_time();
    }
    return change;
  };
  const bool settled = board_.settle(std::move(waiting), plan_, [&] { return bound() > 0; });
  // A plan that is just as good is kept too: it opens new ways to improve.
  const long long change = settled ? bound() : 1;
  if (change <= 0) {
    for (std::size_t i = 0; i < plan_.size(); ++i) {
      if (touched[i]) plan_[i] = board_.plan()[i];
    }
    return change < 0;
  }
  for (std::size_t i = 0; i < plan_.size(); ++i) {
    if (touched[i] && !board_.plan()[i].empty()) board_.take_out(static_cast<int>(i));
  }
  for (std::size_t i = 0; i < plan_.size(); ++i) {
    if (touched[i]) board_.put(static_cast<int>(i), plan_[i]);
  }
  return false;
}

void MixImprover::run(Random& random, double max_seconds) {
  using Clock = std::chrono::steady_clock;
  const Clock::time_point start = Clock::now();
  while (std::chrono::duration<double>(Clock::now() - start).count() < max_seconds) {
    const int train = draw_late_train(random);
    if (train < 0) return;
    ++rounds_;
    if (improve(train, random)) ++kept_;
  }
}

}  // namespace rail_recovery
