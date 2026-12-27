// first_plan.cpp: implementation of first_plan.hpp.
#include "first_plan.hpp"

#include <algorithm>
#include <deque>

bool plan_in_order(const Problem& problem, const std::vector<int>& order, Random& random,
                   const Deadline& clock, double until, std::vector<Plan>& plans) {
  constexpr int kSlot = 60;
  constexpr double kRaise = 100.0;
  Occupancy occupancy(problem, kSlot, 1.0, false);
  for (std::size_t i = 0; i < plans.size(); ++i) {
    if (!plans[i].empty()) occupancy.insert(static_cast<int>(i), plans[i]);
  }
  RouteSearch search(problem, occupancy);
  search.stop_at(clock, until);
  std::deque<int> waiting(order.begin(), order.end());
  while (!waiting.empty()) {
    if (clock.seconds() > until) return false;
    const int i = waiting.front();
    waiting.pop_front();
    Plan& plan = plans[static_cast<std::size_t>(i)];
    plan = search.find(i, true, random());
    if (plan.empty()) {
      // Shut in: go the way that disturbs the others least, and plan those again. The price
      // of the disputed places rises, so that the same trains do not take turns for ever.
      plan = search.find(i, false, random());
      if (plan.empty()) return false;  // out of time
      each_plan_use(problem, i, plan, [&](int track, int from, int to) {
        const std::vector<int> others = occupancy.users(track, from, to);
        if (!others.empty()) occupancy.raise(track, from, std::min(to, from + 86400), kRaise);
        for (const int other : others) {
          Plan& out = plans[static_cast<std::size_t>(other)];
          occupancy.erase(other, out);
          out.clear();
          waiting.push_back(other);
        }
      });
    }
    occupancy.insert(i, plan);
  }
  return true;
}
