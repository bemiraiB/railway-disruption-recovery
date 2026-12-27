// lns.hpp: MAPF-LNS (Li et al., IJCAI 2021) on DISPLIB tracks.
//
// Takes a group of trains out, plans them again one by one in random order and keeps
// the result only when it is strictly better. Groups come from three rules, chosen
// adaptively: around the most delayed train, around a busy place, and at random.
#pragma once
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"

struct LnsStats {
  long long iterations = 0;
  long long accepted = 0;
};

class Lns {
 public:
  Lns(const Problem& problem, std::vector<Plan>& plans, Random& random);
  void run(int group_size, const Deadline& clock, double until, double replan_seconds,
           LnsStats& stats);

 private:
  std::vector<int> choose_group(std::size_t size);
  std::vector<int> delay_group(std::size_t size);
  std::vector<int> place_group(std::size_t size);
  std::vector<int> random_group(std::size_t size);
  void walk(int train, std::size_t step, std::size_t size, std::vector<int>& group);
  void collect(int track, std::size_t size, std::vector<int>& group);
  long long cost(int train, const Plan& plan) const {
    const Train& spec = problem_.trains[static_cast<std::size_t>(train)];
    return exit_cost(spec, counted_exit(spec, plan));
  }
  long long delay(int train) const {  // weighted
    const Train& spec = problem_.trains[static_cast<std::size_t>(train)];
    return exit_cost(spec, counted_exit(spec, plans_[static_cast<std::size_t>(train)]) - spec.solo_exit);
  }

  const Problem& problem_;
  std::vector<Plan>& plans_;
  Random& random_;
  Occupancy occupancy_;
  RouteSearch search_;
  std::vector<char> tabu_;
  std::vector<int> junctions_;
  std::vector<double> weights_{1.0, 1.0, 1.0};
  std::size_t rule_ = 0;
};
