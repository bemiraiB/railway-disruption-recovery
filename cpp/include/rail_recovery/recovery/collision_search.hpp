// Collision search: the MAPF-LNS2 repair, rebuilt for trains. A rival of safe-mix.
//
// MAPF-LNS2 (Li, Chen, Harabor, Stuckey and Koenig, AAAI 2022) starts from a plan with
// clashes and repeats: pick a small group of trains, replan them one by one with a search that
// clashes as little as possible, and keep the result when no more pairs of trains clash than
// before. It stops when nobody clashes. Written from the paper; no code copied. Three rules
// pick the group, and the one that has removed most clashes lately is used most:
//
//   collision-based: a train that clashes and trains connected to it through clashes;
//   failure-based: a clashing train and the trains that pass its start cell;
//   random: any train, more often one with many clashes.
//
// Different from the paper because trains are not robots: targets never stay blocked (a train
// leaves the map there), so the failure-based rule only looks at the start cell; the first
// plan is the late timetable instead of a plan from scratch; and nobody may enter the cell
// of a broken-down train before its repair. The last two make the rival stronger.
//
// Purpose:
//   Declare the rival.
//
// Inputs:
//   The rail graph, the trains, breakdown walls, a horizon and a first plan with clashes.
//
// Outputs:
//   The plan and the number of clashing pairs left; valid when that is zero.
//
// Example:
//   CollisionSearch search(graph, trains, &walls, now, horizon, random);
//   bool valid = search.run(late_timetable, /*group_size=*/8, /*max_seconds=*/10.0);

#pragma once

#include <array>
#include <limits>
#include <set>
#include <vector>

#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/random.hpp"
#include "rail_recovery/recovery/occupancy.hpp"

namespace rail_recovery {

class CollisionSearch {
 public:
  CollisionSearch(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                  const std::vector<int>* walls, int current_time, int horizon, Random& random);
  CollisionSearch(const CollisionSearch&) = delete;  // members refer to each other
  CollisionSearch& operator=(const CollisionSearch&) = delete;

  // Runs until nobody clashes (true), or until the time is up or `patience` rounds in a row
  // did not lower the number of clashing pairs (false). The rival has no patience limit.
  bool run(std::vector<Path> first_plan, int group_size, double max_seconds,
           int patience = std::numeric_limits<int>::max());

  const std::vector<Path>& paths() const { return paths_; }
  int clashing_pairs() const { return pairs_; }
  int clashing_pairs_at_start() const { return pairs_at_start_; }
  int rounds() const { return rounds_; }
  int searches() const { return searches_; }

 private:
  enum Rule : int { kCollision = 0, kFailure = 1, kRandom = 2 };

  void put(int train, Path path);
  void take_out(int train);
  int degree(int train) const {
    return static_cast<int>(clashes_[static_cast<std::size_t>(train)].size());
  }
  // A train drawn with probability proportional to its clashes plus `extra`.
  int draw_by_degree(int extra);
  int draw_from(const std::set<int>& group);
  Rule choose_rule();
  std::vector<int> pick_group(Rule rule, int size);
  std::set<int> collision_group(std::size_t size);
  std::set<int> failure_group(std::size_t size);
  std::set<int> random_group(std::size_t size);
  // Lets `train` walk at random from a random point of its path until it meets a train
  // that is not in the group; -1 when it meets nobody.
  int first_met_on_walk(int train, const std::set<int>& group);

  const RailGraph& graph_;
  const std::vector<PricedTrain>& trains_;
  Random& random_;
  PriceTable table_;
  Occupancy occupancy_;
  IntervalSearch search_;
  std::vector<Path> paths_;
  std::vector<std::set<int>> clashes_;  // per train the trains it clashes with
  std::array<double, 3> weights_{{1.0, 1.0, 1.0}};
  int pairs_ = 0;
  int pairs_at_start_ = 0;
  int rounds_ = 0;
  int searches_ = 0;
};

}  // namespace rail_recovery
