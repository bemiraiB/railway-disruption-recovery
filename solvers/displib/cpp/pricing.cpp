// pricing.cpp: implementation of pricing.hpp.
#include "pricing.hpp"

#include <algorithm>
#include <cmath>
#include <deque>
#include <set>

namespace {

class Pricing {
 public:
  Pricing(const Problem& problem, const PricingSettings& settings, Random& random)
      : problem_(problem), settings_(settings), random_(random),
        occupancy_(problem, settings.slot_seconds, settings.base, true),
        search_(problem, occupancy_), plans_(problem.trains.size()),
        increment_(settings.increment) {}

  bool run(const Deadline& clock, double until, PricingStats& stats);
  std::vector<Plan>& plans() { return plans_; }
  const Occupancy& occupancy() const { return occupancy_; }

 private:
  void replan(std::vector<int> trains) {
    for (const int i : trains) occupancy_.erase(i, plans_[static_cast<std::size_t>(i)]);
    std::shuffle(trains.begin(), trains.end(), random_);
    for (const int i : trains) plan(i);
  }
  void plan(int i) {
    Plan& plan = plans_[static_cast<std::size_t>(i)];
    plan = search_.find(i, false, random_());
    occupancy_.insert(i, plan);
  }
  void perturb();

  const Problem& problem_;
  const PricingSettings& settings_;
  Random& random_;
  Occupancy occupancy_;
  RouteSearch search_;
  std::vector<Plan> plans_;
  double increment_;
};

void Pricing::perturb() {
  occupancy_.scale(settings_.scale);
  increment_ = std::min(increment_ * settings_.scale, 1e6);
  std::set<int> clashing;
  for (const Clash& clash : occupancy_.clashes()) {
    clashing.insert(clash.a);
    clashing.insert(clash.b);
  }
  std::vector<int> chosen(clashing.begin(), clashing.end());
  std::shuffle(chosen.begin(), chosen.end(), random_);
  const double share = std::ceil(static_cast<double>(chosen.size()) * settings_.replan_share);
  chosen.resize(std::min(chosen.size(), static_cast<std::size_t>(std::max(1.0, share))));
  replan(std::move(chosen));
}

bool Pricing::run(const Deadline& clock, double until, PricingStats& stats) {
  if (settings_.timetable_start) {
    const Occupancy empty(problem_, settings_.slot_seconds, settings_.base, false);
    RouteSearch alone(problem_, empty);
    for (std::size_t i = 0; i < plans_.size(); ++i) {
      plans_[i] = alone.find(static_cast<int>(i), true, random_());
      occupancy_.insert(static_cast<int>(i), plans_[i]);
    }
  } else {
    for (std::size_t i = 0; i < plans_.size(); ++i) plan(static_cast<int>(i));
  }
  stats.clashes_at_start = occupancy_.clashes().size();
  std::size_t best = stats.clashes_at_start;
  int stalled = 0;
  while (!occupancy_.clashes().empty() && clock.seconds() < until) {
    const Clash clash = occupancy_.clashes()[random_() % occupancy_.clashes().size()];
    const int length = clash.to - clash.from + 1;
    occupancy_.raise(clash.track, clash.from, clash.to,
                     increment_ * std::max(1.0, settings_.clash_unit / length));
    replan(occupancy_.users(clash.track, clash.from, clash.to));
    ++stats.rounds;
    // Stagnation as in the authors' program.
    const std::size_t now = occupancy_.clashes().size();
    if (now < best) {
      best = now;
      stalled = 0;
      continue;
    }
    if (++stalled < settings_.stagnation_rounds) continue;
    const double grown = static_cast<double>(best) + std::max(10.0, 0.2 * static_cast<double>(best));
    if (static_cast<double>(now) >= grown || stalled >= 3 * settings_.stagnation_rounds) {
      perturb();
      ++stats.perturbations;
      best = now;
      stalled = 0;
    }
  }
  stats.clashes_at_end = occupancy_.clashes().size();
  return stats.clashes_at_end == 0;
}

// Trains to take out so that no clash is left: always the one that clashes most.
std::vector<int> trains_to_repair(const std::vector<Clash>& clashes, std::size_t trains) {
  std::vector<std::multiset<int>> with(trains);
  for (const Clash& clash : clashes) {
    with[static_cast<std::size_t>(clash.a)].insert(clash.b);
    with[static_cast<std::size_t>(clash.b)].insert(clash.a);
  }
  std::vector<int> chosen;
  while (true) {
    const auto worst = std::max_element(
        with.begin(), with.end(), [](const auto& a, const auto& b) { return a.size() < b.size(); });
    if (worst->empty()) return chosen;
    const int k = static_cast<int>(worst - with.begin());
    for (const int other : *worst) with[static_cast<std::size_t>(other)].erase(k);
    worst->clear();
    chosen.push_back(k);
  }
}

}  // namespace

bool plan_in_order(const Problem& problem, const std::vector<int>& order, Random& random,
                   const Deadline& clock, double until, std::vector<Plan>& plans) {
  constexpr int kSlot = 60;
  constexpr double kRaise = 100.0;
  Occupancy occupancy(problem, kSlot, 1.0, false);
  for (std::size_t i = 0; i < plans.size(); ++i) {
    if (!plans[i].empty()) occupancy.insert(static_cast<int>(i), plans[i]);
  }
  RouteSearch search(problem, occupancy);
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
      for (std::size_t k = 0; k + 1 < plan.size(); ++k) {
        const int track = problem.trains[static_cast<std::size_t>(i)]
                              .ops[static_cast<std::size_t>(plan[k].op)].track;
        if (track < 0) continue;
        const int from = plan[k].start;
        const int to = plan[k + 1].start + problem.closed_after();
        const std::vector<int> others = occupancy.users(track, from, to);
        if (!others.empty()) occupancy.raise(track, from, to, kRaise);
        for (const int other : others) {
          Plan& out = plans[static_cast<std::size_t>(other)];
          occupancy.erase(other, out);
          out.clear();
          waiting.push_back(other);
        }
      }
    }
    occupancy.insert(i, plan);
  }
  return true;
}

std::vector<Plan> run_pricing(const Problem& problem, const PricingSettings& settings,
                              const Deadline& clock, double price_until, double repair_until,
                              Random& random, PricingStats& stats) {
  Pricing pricing(problem, settings, random);
  stats.solved = pricing.run(clock, price_until, stats);
  std::vector<Plan> plans = std::move(pricing.plans());
  if (stats.solved) return plans;
  std::vector<int> order = trains_to_repair(pricing.occupancy().clashes(), plans.size());
  std::shuffle(order.begin(), order.end(), random);
  for (const int i : order) plans[static_cast<std::size_t>(i)].clear();
  stats.repaired = plan_in_order(problem, order, random, clock, repair_until, plans);
  if (!stats.repaired) plans.clear();
  return plans;
}
