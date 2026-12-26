// lns.cpp: implementation of Lns (see lns.hpp).
#include "lns.hpp"

#include <algorithm>
#include <deque>
#include <numeric>

namespace {
constexpr double kReaction = 0.01;
constexpr int kExtraWalks = 10;

void add(std::vector<int>& group, int train) {
  if (std::find(group.begin(), group.end(), train) == group.end()) group.push_back(train);
}
}  // namespace

Lns::Lns(const Problem& problem, std::vector<Plan>& plans, Random& random)
    : problem_(problem), plans_(plans), random_(random), occupancy_(problem, 60, 1.0, false),
      search_(problem, occupancy_), tabu_(plans.size(), 0) {
  for (std::size_t i = 0; i < plans.size(); ++i) occupancy_.insert(static_cast<int>(i), plans[i]);
  for (int track = 0; track < problem.tracks; ++track) {
    if (problem.track_neighbours[static_cast<std::size_t>(track)].size() >= 3) {
      junctions_.push_back(track);
    }
  }
}

// A random walk of `train` that could still beat its current exit collects the trains in its way.
void Lns::walk(int train, std::size_t step, std::size_t size, std::vector<int>& group) {
  const Train& spec = problem_.trains[static_cast<std::size_t>(train)];
  const Plan& plan = plans_[static_cast<std::size_t>(train)];
  const long long most = plan_cost(spec, plan);
  long long paid = 0;
  int op = plan[step].op;
  int time = plan[step].start;
  while (group.size() < size && !spec.ops[static_cast<std::size_t>(op)].next.empty()) {
    const Operation& here = spec.ops[static_cast<std::size_t>(op)];
    std::vector<int> options = here.next;
    std::shuffle(options.begin(), options.end(), random_);
    bool moved = false;
    for (const int next : options) {
      const Operation& there = spec.ops[static_cast<std::size_t>(next)];
      const int start = std::max(time + here.duration, there.earliest);
      const long long more = step_cost(spec, next, start);
      if (std::max(start + there.to_go, there.exit_floor) + paid + more + there.least_later >= most) continue;
      paid += more;
      for (const Hold& hold : there.holds) {
        for (const int other : occupancy_.users(hold.track, start, start + there.duration)) {
          if (other != train) add(group, other);
        }
      }
      op = next;
      time = start;
      moved = true;
      break;
    }
    if (!moved) return;
  }
}

std::vector<int> Lns::delay_group(std::size_t size) {
  int seed = -1;
  for (std::size_t i = 0; i < plans_.size(); ++i) {
    const int train = static_cast<int>(i);
    if (!tabu_[i] && delay(train) > 0 && (seed < 0 || delay(train) > delay(seed))) seed = train;
  }
  if (seed < 0) {
    std::fill(tabu_.begin(), tabu_.end(), 0);
    return {};
  }
  tabu_[static_cast<std::size_t>(seed)] = 1;
  std::vector<int> group{seed};
  walk(seed, 0, size, group);
  int train = seed;
  for (int extra = 0; group.size() < size && extra < kExtraWalks; ++extra) {
    walk(train, random_() % plans_[static_cast<std::size_t>(train)].size(), size, group);
    train = group[random_() % group.size()];
  }
  if (group.size() < 2) group.clear();
  return group;
}

// Trains that use `track` closest to a random time.
void Lns::collect(int track, std::size_t size, std::vector<int>& group) {
  const auto& uses = occupancy_.uses(track);
  if (uses.empty()) return;
  const int time = static_cast<int>(random_() % static_cast<std::uint64_t>(uses.back().to + 1));
  std::vector<std::pair<int, int>> near;
  for (const Use& use : uses) {
    near.push_back({std::max({0, use.from - time, time - use.to}), use.train});
  }
  std::sort(near.begin(), near.end());
  for (const auto& [distance, train] : near) {
    if (group.size() >= size) return;
    add(group, train);
  }
}

std::vector<int> Lns::place_group(std::size_t size) {
  if (junctions_.empty()) return {};
  const int start = junctions_[random_() % junctions_.size()];
  std::vector<int> group;
  std::vector<char> seen(static_cast<std::size_t>(problem_.tracks), 0);
  std::deque<int> queue{start};
  seen[static_cast<std::size_t>(start)] = 1;
  while (!queue.empty() && group.size() < size) {
    const int track = queue.front();
    queue.pop_front();
    const auto& neighbours = problem_.track_neighbours[static_cast<std::size_t>(track)];
    if (neighbours.size() >= 3) collect(track, size, group);
    for (const int next : neighbours) {
      if (seen[static_cast<std::size_t>(next)]) continue;
      seen[static_cast<std::size_t>(next)] = 1;
      queue.push_back(next);
    }
  }
  return group;
}

std::vector<int> Lns::random_group(std::size_t size) {
  std::vector<int> group(plans_.size());
  std::iota(group.begin(), group.end(), 0);
  std::shuffle(group.begin(), group.end(), random_);
  group.resize(std::min(size, group.size()));
  return group;
}

std::vector<int> Lns::choose_group(std::size_t size) {
  std::discrete_distribution<std::size_t> pick(weights_.begin(), weights_.end());
  rule_ = pick(random_);
  if (rule_ == 0) return delay_group(size);
  if (rule_ == 1) return place_group(size);
  return random_group(size);
}

void Lns::run(int group_size, const Deadline& clock, double until, double replan_seconds,
              LnsStats& stats) {
  std::vector<Plan> saved;
  while (clock.seconds() < until) {
    ++stats.iterations;
    std::vector<int> group = choose_group(static_cast<std::size_t>(group_size));
    if (group.empty()) {
      if (rule_ == 1) weights_[rule_] *= 1.0 - kReaction;
      continue;
    }
    std::shuffle(group.begin(), group.end(), random_);
    long long before = 0;
    saved.clear();
    for (const int i : group) {
      Plan& plan = plans_[static_cast<std::size_t>(i)];
      before += cost(i, plan);
      occupancy_.erase(i, plan);
      saved.push_back(std::move(plan));
      plan.clear();
    }
    const double limit = std::min(until, clock.seconds() + replan_seconds);
    search_.stop_at(clock, until);
    long long after = 0;
    bool keep = true;
    for (const int i : group) {
      Plan plan;
      if (clock.seconds() < limit) plan = search_.find(i, true, random_());
      if (!plan.empty()) after += cost(i, plan);
      if (plan.empty() || after >= before) {
        keep = false;
        break;
      }
      occupancy_.insert(i, plan);
      plans_[static_cast<std::size_t>(i)] = std::move(plan);
    }
    double& weight = weights_[rule_];
    if (keep) {
      ++stats.accepted;
      weight = kReaction * static_cast<double>(before - after) / static_cast<double>(group.size()) +
               (1.0 - kReaction) * weight;
      continue;
    }
    weight *= 1.0 - kReaction;
    for (const int i : group) {
      Plan& plan = plans_[static_cast<std::size_t>(i)];
      if (!plan.empty()) occupancy_.erase(i, plan);
    }
    for (std::size_t g = 0; g < group.size(); ++g) {
      occupancy_.insert(group[g], saved[g]);
      plans_[static_cast<std::size_t>(group[g])] = std::move(saved[g]);
    }
  }
}
