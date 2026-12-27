// mix.hpp: repeated safe-mix on DISPLIB tracks.
//
// Starts from any valid plan, which is the safe plan. A round gives one late train the way
// that is cheapest when sharing a second of track with another train costs a price. The trains in
// its way are taken out and placed again one by one: on the earliest free way; else, a few times
// per train, by pushing others out of the way; else on their way in the safe plan, for good.
// Two ways of the safe plan never clash, so nobody ever takes out a train that is back on
// its safe way, and every round ends with a valid plan. It is kept when the exits did not
// get later in total; then it is the safe plan of the next round.
#pragma once
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"

struct MixSettings {
  double lowest_price = 0.03;  // of one shared second, drawn anew in every round
  double highest_price = 3.0;
  int max_pushes = 3;  // per train and round, before it takes its safe way
};

struct MixStats {
  long long rounds = 0;
  long long kept = 0;
  long long better = 0;
  long long safe_ways = 0;
  long long first_mixes = 0;
};

class SafeMix {
 public:
  // `plans` must be valid; it is changed in place and stays valid between rounds.
  SafeMix(const Problem& problem, std::vector<Plan>& plans, Random& random,
          const MixSettings& settings);
  // First mixes: every train at its earliest times, clashing trains taken out and placed again.
  // Tries random orders until `until` and keeps the best plan, if it beats the current one.
  // With a `late` timetable the first `late_mixes` mixes start from it, not from the earliest times.
  void first_mixes(const std::vector<Plan>& late, int late_mixes, const Deadline& clock,
                   double until, MixStats& stats);
  // Repeated safe-mix until `until`.
  void run(const Deadline& clock, double until, MixStats& stats);

 private:
  int draw_late_train();
  // Places all waiting trains. With `bounded`, gives up once the exits must get later in
  // total. False when it gave up or the time was over.
  bool settle(std::vector<int> waiting, bool bounded, const Deadline& clock, double until,
              MixStats& stats);
  long long least_change() const;  // of the weighted sum of exit times, with waiting trains at their best
  void finish(bool keep);          // makes the new plan the safe plan, or goes back to it
  void round(int train, const Deadline& clock, double until, MixStats& stats);
  // Takes out the trains in the way of `plan`; false when one of them is on its safe way.
  bool clear_way(int train, const Plan& plan, std::vector<int>& waiting);
  void put(int train, Plan plan);
  void take_out(int train);

  const Problem& problem_;
  std::vector<Plan>& safe_;
  Random& random_;
  MixSettings settings_;
  Occupancy occupancy_;
  RouteSearch search_;
  std::vector<Plan> now_;  // the plan being changed; empty: the train waits
  std::vector<char> touched_;
  std::vector<int> changed_;
  std::vector<char> locked_;
  std::vector<int> pushes_;
};
