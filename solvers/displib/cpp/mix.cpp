// mix.cpp: implementation of SafeMix (see mix.hpp).
#include "mix.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

SafeMix::SafeMix(const Problem& problem, std::vector<Plan>& plans, Random& random,
                 const MixSettings& settings)
    : problem_(problem), safe_(plans), random_(random), settings_(settings),
      occupancy_(problem, 60, 1.0, false), search_(problem, occupancy_), now_(plans),
      touched_(plans.size(), 0), locked_(plans.size(), 0), pushes_(plans.size(), 0) {
  for (std::size_t i = 0; i < plans.size(); ++i) occupancy_.insert(static_cast<int>(i), plans[i]);
}

int SafeMix::draw_late_train() {
  long long total = 0;
  const auto late = [&](std::size_t i) {
    const Train& train = problem_.trains[i];
    return exit_cost(train, counted_exit(train, safe_[i]) - train.solo_exit);
  };
  for (std::size_t i = 0; i < safe_.size(); ++i) total += late(i);
  if (total <= 0) return -1;
  long long ticket = static_cast<long long>(random_() % static_cast<std::uint64_t>(total));
  for (std::size_t i = 0; i < safe_.size(); ++i) {
    ticket -= late(i);
    if (ticket < 0) return static_cast<int>(i);
  }
  return -1;
}

void SafeMix::put(int train, Plan plan) {
  occupancy_.insert(train, plan);
  now_[static_cast<std::size_t>(train)] = std::move(plan);
}

void SafeMix::take_out(int train) {
  const std::size_t i = static_cast<std::size_t>(train);
  occupancy_.erase(train, now_[i]);
  now_[i].clear();
  if (!touched_[i]) changed_.push_back(train);
  touched_[i] = 1;
}

bool SafeMix::clear_way(int train, const Plan& plan, std::vector<int>& waiting) {
  const Train& spec = problem_.trains[static_cast<std::size_t>(train)];
  std::vector<int> others;
  for (std::size_t k = 0; k + 1 < plan.size(); ++k) {
    const int track = spec.ops[static_cast<std::size_t>(plan[k].op)].track;
    if (track < 0) continue;
    for (const int other :
         occupancy_.users(track, plan[k].start, plan[k + 1].start + problem_.closed_after())) {
      others.push_back(other);
    }
  }
  std::sort(others.begin(), others.end());
  others.erase(std::unique(others.begin(), others.end()), others.end());
  for (const int other : others) {
    if (locked_[static_cast<std::size_t>(other)]) return false;
  }
  for (const int other : others) {
    take_out(other);
    waiting.push_back(other);
  }
  return true;
}

long long SafeMix::least_change() const {
  long long change = 0;
  for (const int train : changed_) {
    const std::size_t i = static_cast<std::size_t>(train);
    const Train& spec = problem_.trains[i];
    change += exit_cost(spec, (now_[i].empty() ? spec.solo_exit : counted_exit(spec, now_[i])) -
                                  counted_exit(spec, safe_[i]));
  }
  return change;
}

bool SafeMix::settle(std::vector<int> waiting, bool bounded, const Deadline& clock, double until,
                     MixStats& stats) {
  while (!waiting.empty()) {
    if (clock.seconds() > until || (bounded && least_change() > 0)) return false;
    const int train = waiting.front();
    const std::size_t i = static_cast<std::size_t>(train);
    waiting.erase(waiting.begin());
    Plan plan = search_.find(train, true, random_());
    if (plan.empty() && pushes_[i] < settings_.max_pushes) {
      ++pushes_[i];
      plan = search_.find(train, false, random_());
      if (!clear_way(train, plan, waiting)) plan.clear();
    }
    if (plan.empty()) {
      plan = safe_[i];
      locked_[i] = 1;
      ++stats.safe_ways;
      if (!clear_way(train, plan, waiting)) throw std::logic_error("SafeMix: safe plan clashes");
    }
    put(train, std::move(plan));
  }
  return true;
}

void SafeMix::finish(bool keep) {
  if (keep) {
    for (const int i : changed_) safe_[static_cast<std::size_t>(i)] = now_[static_cast<std::size_t>(i)];
  } else {
    const std::vector<int> changed = changed_;
    for (const int i : changed) {
      if (!now_[static_cast<std::size_t>(i)].empty()) take_out(i);
    }
    for (const int i : changed) put(i, safe_[static_cast<std::size_t>(i)]);
  }
  for (const int train : changed_) {
    const std::size_t i = static_cast<std::size_t>(train);
    touched_[i] = locked_[i] = 0;
    pushes_[i] = 0;
  }
  changed_.clear();
}

void SafeMix::first_mixes(const std::vector<Plan>& late, int late_mixes, const Deadline& clock,
                          double until, MixStats& stats) {
  constexpr double kFewestClashes = 100.0;  // price of a shared second
  const Occupancy empty(problem_, 60, 1.0, false);
  RouteSearch alone(problem_, empty);
  occupancy_.set_base(kFewestClashes);
  for (int mix = 0; clock.seconds() < until; ++mix) {
    const bool from_late = !late.empty() && mix < late_mixes;
    const int trains = static_cast<int>(now_.size());
    for (int i = 0; i < trains; ++i) take_out(i);
    // Placed in random order, a train keeps its earliest times unless somebody is in its way.
    std::vector<int> order(now_.size());
    for (int i = 0; i < trains; ++i) order[static_cast<std::size_t>(i)] = i;
    std::shuffle(order.begin(), order.end(), random_);
    std::vector<int> waiting;
    for (const int i : order) {
      Plan plan = from_late ? late[static_cast<std::size_t>(i)] : alone.find(i, true, random_());
      bool free = true;
      const Train& spec = problem_.trains[static_cast<std::size_t>(i)];
      for (std::size_t k = 0; free && k + 1 < plan.size(); ++k) {
        const int track = spec.ops[static_cast<std::size_t>(plan[k].op)].track;
        free = track < 0 || occupancy_.is_free(track, plan[k].start,
                                               plan[k + 1].start + problem_.closed_after());
      }
      if (free) {
        put(i, std::move(plan));
      } else {
        waiting.push_back(i);
      }
    }
    // Trains that stand on a track from the start block others there, so they go first.
    std::stable_partition(waiting.begin(), waiting.end(), [&](int i) {
      return problem_.trains[static_cast<std::size_t>(i)].ops[0].track >= 0;
    });
    const bool settled = settle(std::move(waiting), false, clock, until, stats);
    if (settled) ++stats.first_mixes;
    finish(settled && least_change() < 0);
  }
}

void SafeMix::round(int train, const Deadline& clock, double until, MixStats& stats) {
  ++stats.rounds;
  const std::size_t first = static_cast<std::size_t>(train);
  const double ratio = settings_.highest_price / settings_.lowest_price;
  const double draw = static_cast<double>(random_() >> 11) * 0x1.0p-53;
  occupancy_.set_base(settings_.lowest_price * std::pow(ratio, draw));
  take_out(train);
  // A way that ends later than now, or saves less than its clashes cost, is no use.
  Plan plan = search_.find(train, false, random_(), safe_[first].back().start);
  bool keep = false;
  if (!plan.empty()) {
    std::vector<int> waiting;
    clear_way(train, plan, waiting);  // nobody is locked yet
    put(train, std::move(plan));
    std::shuffle(waiting.begin(), waiting.end(), random_);
    keep = settle(std::move(waiting), true, clock, until, stats) && least_change() <= 0;
  }
  if (keep) {
    ++stats.kept;
    if (least_change() < 0) ++stats.better;
  }
  finish(keep);
}

void SafeMix::run(const Deadline& clock, double until, MixStats& stats) {
  while (clock.seconds() < until) {
    const int train = draw_late_train();
    if (train < 0) return;
    round(train, clock, until, stats);
  }
}
