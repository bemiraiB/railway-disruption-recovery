// collisions.cpp: implementation of CollisionSearch (see collisions.hpp).
#include "collisions.hpp"

#include <algorithm>
#include <iterator>
#include <limits>

namespace {
constexpr double kClashPrice = 1e7;  // seconds: fewer clashes come first, an earlier exit second
constexpr double kReaction = 0.1;    // the paper's gamma
constexpr int kGrowthAttempts = 50;
}  // namespace

CollisionSearch::CollisionSearch(const Problem& problem, std::vector<Plan> plans, Random& random)
    : problem_(problem), random_(random), occupancy_(problem, 60, 1.0, false),
      search_(problem, occupancy_), plans_(plans.size()), clashes_(plans.size()) {
  search_.price_per_clash(kClashPrice);
  for (std::size_t i = 0; i < plans.size(); ++i) put(static_cast<int>(i), std::move(plans[i]));
}

void CollisionSearch::put(int train, Plan plan) {
  const std::size_t i = static_cast<std::size_t>(train);
  const Train& spec = problem_.trains[i];
  for (std::size_t k = 0; k + 1 < plan.size(); ++k) {
    const int track = spec.ops[static_cast<std::size_t>(plan[k].op)].track;
    if (track < 0) continue;
    for (const int other :
         occupancy_.users(track, plan[k].start, plan[k + 1].start + problem_.closed_after())) {
      if (!clashes_[i].insert(other).second) continue;
      clashes_[static_cast<std::size_t>(other)].insert(train);
      ++pairs_;
    }
  }
  occupancy_.insert(train, plan);
  plans_[i] = std::move(plan);
}

void CollisionSearch::take_out(int train) {
  const std::size_t i = static_cast<std::size_t>(train);
  for (const int other : clashes_[i]) {
    clashes_[static_cast<std::size_t>(other)].erase(train);
    --pairs_;
  }
  clashes_[i].clear();
  occupancy_.erase(train, plans_[i]);
  plans_[i].clear();
}

int CollisionSearch::draw_by_degree(int extra) {
  std::uint64_t total = 0;
  for (std::size_t i = 0; i < clashes_.size(); ++i) total += static_cast<std::uint64_t>(degree(i) + extra);
  std::uint64_t ticket = random_() % total;
  for (std::size_t i = 0; i < clashes_.size(); ++i) {
    const std::uint64_t share = static_cast<std::uint64_t>(degree(i) + extra);
    if (ticket < share) return static_cast<int>(i);
    ticket -= share;
  }
  return 0;
}

int CollisionSearch::draw_from(const std::set<int>& group) {
  auto it = group.begin();
  std::advance(it, static_cast<std::ptrdiff_t>(random_() % group.size()));
  return *it;
}

int CollisionSearch::first_met_on_walk(int train, const std::set<int>& group) {
  const Train& spec = problem_.trains[static_cast<std::size_t>(train)];
  const Plan& plan = plans_[static_cast<std::size_t>(train)];
  const Step& from = plan[random_() % plan.size()];
  int op = from.op;
  int time = from.start;
  while (!spec.ops[static_cast<std::size_t>(op)].next.empty()) {
    const Operation& here = spec.ops[static_cast<std::size_t>(op)];
    const int next = here.next[random_() % here.next.size()];
    const Operation& there = spec.ops[static_cast<std::size_t>(next)];
    int start = std::max(time + here.duration, there.earliest);
    // Half of the time it waits until the next track gets free, as a random walk with waiting would.
    if (there.track >= 0 && random_() % 2 == 0) {
      start = std::max(start, occupancy_.next_release(there.track, start));
    }
    if (there.track >= 0) {
      for (const int other : occupancy_.users(there.track, start, start + there.duration + problem_.closed_after())) {
        if (other != train && group.count(other) == 0) return other;
      }
    }
    op = next;
    time = start;
  }
  return -1;
}

void CollisionSearch::grow(std::set<int>& group, std::size_t size) {
  for (int tries = 0; group.size() < size && tries < kGrowthAttempts; ++tries) {
    const int met = first_met_on_walk(draw_from(group), group);
    if (met >= 0) group.insert(met);
  }
}

std::set<int> CollisionSearch::collision_group(std::size_t size) {
  const int first = draw_by_degree(0);
  std::set<int> component{first};
  std::vector<int> queue{first};
  for (std::size_t q = 0; q < queue.size(); ++q) {
    for (const int other : clashes_[static_cast<std::size_t>(queue[q])]) {
      if (component.insert(other).second) queue.push_back(other);
    }
  }
  if (component.size() <= size) {
    grow(component, size);
    return component;
  }
  std::set<int> group{first};
  int at = first;
  while (group.size() < size) {  // a random walk along clashes; the component is large enough
    at = draw_from(clashes_[static_cast<std::size_t>(at)]);
    group.insert(at);
  }
  return group;
}

std::set<int> CollisionSearch::failure_group(std::size_t size) {
  const int first = draw_by_degree(0);
  const Train& spec = problem_.trains[static_cast<std::size_t>(first)];
  std::vector<int> others;
  for (const Step& step : plans_[static_cast<std::size_t>(first)]) {
    const Operation& op = spec.ops[static_cast<std::size_t>(step.op)];
    if (op.track < 0) continue;
    others = occupancy_.users(op.track, op.earliest, std::numeric_limits<int>::max());
    break;
  }
  others.erase(std::remove(others.begin(), others.end(), first), others.end());
  std::shuffle(others.begin(), others.end(), random_);
  if (others.size() > size - 1) others.resize(size - 1);
  std::set<int> group(others.begin(), others.end());
  group.insert(first);
  grow(group, size);
  return group;
}

std::set<int> CollisionSearch::random_group(std::size_t size) {
  std::set<int> group;
  while (group.size() < size) group.insert(draw_by_degree(1));
  return group;
}

std::set<int> CollisionSearch::pick_group(std::size_t size) {
  size = std::min(size, plans_.size());
  if (weights_[0] + weights_[1] + weights_[2] < 1e-6) weights_ = {{1.0, 1.0, 1.0}};
  std::discrete_distribution<std::size_t> pick(weights_.begin(), weights_.end());
  rule_ = pick(random_);
  if (rule_ == 0) return collision_group(size);
  if (rule_ == 1) return failure_group(size);
  return random_group(size);
}

bool CollisionSearch::run(int group_size, const Deadline& clock, double until, CollisionStats& stats) {
  stats.pairs_at_start = pairs_;
  std::vector<Plan> saved;
  while (pairs_ > 0 && clock.seconds() < until) {
    ++stats.rounds;
    const std::set<int> picked = pick_group(static_cast<std::size_t>(group_size));
    std::vector<int> group(picked.begin(), picked.end());
    std::shuffle(group.begin(), group.end(), random_);
    const int before = pairs_;
    saved.clear();
    for (const int i : group) {
      saved.push_back(plans_[static_cast<std::size_t>(i)]);
      take_out(i);
    }
    // More pairs only ever get added, so the round is lost once there are too many.
    std::size_t done = 0;
    for (; done < group.size() && pairs_ <= before && clock.seconds() < until; ++done) {
      put(group[done], search_.find(group[done], false, random_()));
    }
    if (done < group.size() || pairs_ > before) {
      for (std::size_t g = 0; g < done; ++g) take_out(group[g]);
      for (std::size_t g = 0; g < group.size(); ++g) put(group[g], std::move(saved[g]));
    }
    weights_[rule_] = kReaction * std::max(0, before - pairs_) + (1.0 - kReaction) * weights_[rule_];
  }
  stats.pairs_at_end = pairs_;
  if (pairs_ == 0) stats.solved_seconds = clock.seconds();
  return pairs_ == 0;
}
