// collisions.hpp: the MAPF-LNS2 repair (Li et al., AAAI 2022) on DISPLIB tracks. A rival of safe-mix.
//
// Starts from a plan with clashes and repeats: pick a small group of trains, plan them again one by
// one in random order with a search that clashes as little as possible, keep the result when no
// more pairs of trains clash than before. It stops when nobody clashes. Written from the paper, no code
// copied. The same rules as in our Flatland version pick the group, the one that has removed
// most clashes lately most often:
//
//   collision-based: a train that clashes and trains connected to it through clashes;
//   failure-based: a clashing train and the trains that use its first track;
//   random: any train, more often one with many clashes.
//
// Different from the paper: trains leave the network at their exit, so targets never stay
// blocked, and the first plan is the late timetable, which is a better start than planning from scratch.
#pragma once
#include <array>
#include <set>
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"

struct CollisionStats {
  int pairs_at_start = 0;
  int pairs_at_end = 0;
  long long rounds = 0;
  double solved_seconds = -1;  // on the clock of the run; -1: clashes were left
};

class CollisionSearch {
 public:
  CollisionSearch(const Problem& problem, std::vector<Plan> plans, Random& random);
  // True when nobody clashes any more.
  bool run(int group_size, const Deadline& clock, double until, CollisionStats& stats);
  const std::vector<Plan>& plans() const { return plans_; }

 private:
  void put(int train, Plan plan);
  void take_out(int train);
  int degree(std::size_t i) const { return static_cast<int>(clashes_[i].size()); }
  int draw_by_degree(int extra);  // with probability proportional to its clashes plus `extra`
  int draw_from(const std::set<int>& group);
  // Lets `train` walk at random from a random step of its plan until it meets a train
  // outside the group; -1 when it meets nobody.
  int first_met_on_walk(int train, const std::set<int>& group);
  std::set<int> pick_group(std::size_t size);
  std::set<int> collision_group(std::size_t size);
  std::set<int> failure_group(std::size_t size);
  std::set<int> random_group(std::size_t size);
  void grow(std::set<int>& group, std::size_t size);

  const Problem& problem_;
  Random& random_;
  Occupancy occupancy_;
  RouteSearch search_;
  std::vector<Plan> plans_;
  std::vector<std::set<int>> clashes_;  // per train the trains it clashes with
  std::array<double, 3> weights_{{1.0, 1.0, 1.0}};
  std::size_t rule_ = 0;
  int pairs_ = 0;
};
