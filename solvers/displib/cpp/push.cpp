// push.cpp: implementation of PushSearch and PushRepair (see push.hpp).
#include "push.hpp"

#include <algorithm>
#include <limits>
#include <numeric>

bool PushSearch::passes(int track, int from, int to, int& met) const {
  return occupancy_.each_use(track, from, to, [&](const Use& use) {
    if (met >= 0 && use.train != met) return false;
    if (met < 0 && (*protected_)[static_cast<std::size_t>(use.train)]) return false;
    for (const Ban& ban : *bans_) {
      if (ban.train == use.train && (ban.track < 0 || (ban.track == track && ban.from == use.from))) {
        return false;
      }
    }
    met = use.train;
    return true;
  });
}

void PushSearch::offer(int from, int op, int start) {
  const Node& node = nodes_[static_cast<std::size_t>(from)];
  const Operation& here = train_->ops[static_cast<std::size_t>(node.op)];
  const Operation& there = train_->ops[static_cast<std::size_t>(op)];
  int met = node.met;
  const int served = node.start + here.duration;
  const int closed = problem_.closed_after();
  if (here.track >= 0 && start > served &&
      !passes(here.track, served + 1 + closed, start + closed, met)) {
    return;
  }
  const std::uint64_t mixed = (seed_ + static_cast<std::uint64_t>(op)) * 0x9E3779B97F4A7C15ULL;
  queue_.push_back({std::max(start + there.to_go, there.exit_floor), from, op, start, met,
                    static_cast<std::uint32_t>(mixed >> 32)});
  std::push_heap(queue_.begin(), queue_.end(), Later{});
}

// An earlier arrival that can wait until `start` and has met nobody else makes this one useless.
bool PushSearch::dominated(int op, int start, int met) const {
  const Operation& here = train_->ops[static_cast<std::size_t>(op)];
  for (const int label : labels_[static_cast<std::size_t>(op)]) {
    const Node& other = nodes_[static_cast<std::size_t>(label)];
    if (other.start > start || (other.met >= 0 && other.met != met)) continue;
    if (here.track < 0 || other.start == start) return true;
    int after = other.met;
    if (passes(here.track, other.start + here.duration + 1 + problem_.closed_after(),
               start + here.duration + problem_.closed_after(), after) &&
        (after < 0 || after == met)) {
      return true;
    }
  }
  return false;
}

PushSearch::Found PushSearch::find(int train, const std::vector<char>& is_protected,
                                   const std::vector<Ban>& bans, long long limit,
                                   std::uint64_t tie_seed) {
  train_ = &problem_.trains[static_cast<std::size_t>(train)];
  protected_ = &is_protected;
  bans_ = &bans;
  seed_ = tie_seed;
  nodes_.clear();
  queue_.clear();
  if (labels_.size() < train_->ops.size()) labels_.resize(train_->ops.size());
  for (std::size_t i = 0; i < train_->ops.size(); ++i) labels_[i].clear();
  const int exit = static_cast<int>(train_->ops.size()) - 1;
  const int closed = problem_.closed_after();

  const Operation& entry_op = train_->ops[0];
  int met = -1;
  if (entry_op.track >= 0 &&
      !passes(entry_op.track, entry_op.earliest, entry_op.earliest + entry_op.duration + closed, met)) {
    return {};
  }
  nodes_.push_back({0, entry_op.earliest, -1, met});
  int current = 0;
  while (true) {
    if (current >= 0) {
      const Node node = nodes_[static_cast<std::size_t>(current)];
      if (node.op == exit) break;
      const Operation& op = train_->ops[static_cast<std::size_t>(node.op)];
      for (const int next : op.next) {
        offer(current, next,
              std::max(node.start + op.duration, train_->ops[static_cast<std::size_t>(next)].earliest));
      }
      current = -1;
    }
    if (queue_.empty() || queue_.front().f >= limit) return {};
    std::pop_heap(queue_.begin(), queue_.end(), Later{});
    Entry entry = queue_.back();
    queue_.pop_back();
    const Operation& op = train_->ops[static_cast<std::size_t>(entry.op)];
    if (op.track >= 0) {
      const int later = occupancy_.next_release(op.track, entry.start);
      if (later >= 0) offer(entry.from, entry.op, later);
      if (!passes(op.track, entry.start, entry.start + op.duration + closed, entry.met)) continue;
    }
    if (dominated(entry.op, entry.start, entry.met)) continue;
    current = static_cast<int>(nodes_.size());
    nodes_.push_back({entry.op, entry.start, entry.from, entry.met});
    labels_[static_cast<std::size_t>(entry.op)].push_back(current);
  }
  Found found;
  found.met = nodes_[static_cast<std::size_t>(current)].met;
  for (int i = current; i >= 0; i = nodes_[static_cast<std::size_t>(i)].parent) {
    found.plan.push_back({nodes_[static_cast<std::size_t>(i)].op, nodes_[static_cast<std::size_t>(i)].start});
  }
  std::reverse(found.plan.begin(), found.plan.end());
  for (std::size_t k = 0; found.met >= 0 && k + 1 < found.plan.size(); ++k) {
    const int track = train_->ops[static_cast<std::size_t>(found.plan[k].op)].track;
    if (track < 0) continue;
    if (!occupancy_.each_use(track, found.plan[k].start, found.plan[k + 1].start + closed,
                             [&](const Use& use) {
                               found.clash = {use.train, track, use.from};
                               return false;
                             })) {
      break;
    }
  }
  return found;
}

PushRepair::PushRepair(const Problem& problem, std::vector<Plan>& plans, Random& random,
                       const PushSettings& settings)
    : problem_(problem), plans_(plans), random_(random), settings_(settings),
      occupancy_(problem, 60, 1.0, false), search_(problem, occupancy_),
      protected_(plans.size(), 0), visits_(plans.size(), 0) {
  for (std::size_t i = 0; i < plans.size(); ++i) occupancy_.insert(static_cast<int>(i), plans[i]);
}

void PushRepair::put(int train, Plan plan) {
  occupancy_.insert(train, plan);
  plans_[static_cast<std::size_t>(train)] = std::move(plan);
}

void PushRepair::take_out(int train) {
  occupancy_.erase(train, plans_[static_cast<std::size_t>(train)]);
}

bool PushRepair::push_plan(int train, long long& slack, const Deadline& clock, double until,
                           PushStats& stats) {
  const std::size_t i = static_cast<std::size_t>(train);
  if (visits_[i] >= settings_.visits) return false;
  if (visits_[i]++ == 0) visited_.push_back(train);
  const bool first = visited_.size() == 1 && visits_[i] == 1;
  const Plan old = plans_[i];
  const Train& spec = problem_.trains[i];
  const long long old_exit = counted_exit(spec, old);
  take_out(train);
  std::vector<PushSearch::Ban> bans;
  while (clock.seconds() < until) {
    ++stats.searches;
    const long long limit =
        settings_.bounded ? old_exit + slack / spec.weight + (first ? 0 : 1) : std::numeric_limits<long long>::max();
    PushSearch::Found found = search_.find(train, protected_, bans, limit, random_());
    if (found.plan.empty()) break;
    long long left = slack + spec.weight * (old_exit - counted_exit(spec, found.plan));
    put(train, std::move(found.plan));
    if (found.met < 0) {
      slack = left;
      undo_.push_back({train, old});
      return true;
    }
    ++stats.pushes;
    protected_[i] = 1;
    const bool pushed = push_plan(found.met, left, clock, until, stats);
    protected_[i] = 0;
    if (pushed) {
      slack = left;
      undo_.push_back({train, old});
      return true;
    }
    ++stats.failed_pushes;
    take_out(train);
    if (settings_.ban_train) found.clash.track = -1;
    bans.push_back(found.clash);
  }
  put(train, old);
  return false;
}

void PushRepair::call(int train, const Deadline& clock, double until, PushStats& stats) {
  ++stats.calls;
  undo_.clear();
  // The first train must gain at least a second (see push_plan); the sum may stay the same.
  long long slack = 0;
  const bool done = push_plan(train, slack, clock, until, stats);
  if (done && slack < 0) {  // later in total: back to the old plans
    for (const auto& [i, plan] : undo_) take_out(i);
    for (auto& [i, plan] : undo_) put(i, std::move(plan));
  } else if (done && slack > 0) {
    ++stats.better;
  }
  for (const int i : visited_) visits_[static_cast<std::size_t>(i)] = 0;
  visited_.clear();
}

int PushRepair::draw() {
  if (!settings_.draw_late) return static_cast<int>(random_() % plans_.size());
  long long total = 0;
  for (std::size_t i = 0; i < plans_.size(); ++i) total += lateness(i);
  if (total <= 0) return -1;
  long long ticket = static_cast<long long>(random_() % static_cast<std::uint64_t>(total));
  for (std::size_t i = 0; i < plans_.size(); ++i) {
    ticket -= lateness(i);
    if (ticket < 0) return static_cast<int>(i);
  }
  return -1;
}

void PushRepair::run(const Deadline& clock, double until, double call_seconds, PushStats& stats) {
  if (settings_.first_pass) {
    // The planning queue of the paper: the latest train has the highest priority, and trains
    // with a higher priority are protected.
    std::vector<int> order(plans_.size());
    std::iota(order.begin(), order.end(), 0);
    std::vector<long long> late(plans_.size());
    for (std::size_t i = 0; i < plans_.size(); ++i) late[i] = lateness(i);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) {
      return late[static_cast<std::size_t>(a)] > late[static_cast<std::size_t>(b)];
    });
    for (const int i : order) {
      if (clock.seconds() >= until || late[static_cast<std::size_t>(i)] <= 0) break;
      call(i, clock, std::min(until, clock.seconds() + call_seconds), stats);
      protected_[static_cast<std::size_t>(i)] = 1;
    }
    std::fill(protected_.begin(), protected_.end(), 0);
  }
  while (clock.seconds() < until) {
    const int train = draw();
    if (train < 0) return;
    call(train, clock, std::min(until, clock.seconds() + call_seconds), stats);
  }
}
