// route_search.cpp: implementation of RouteSearch (see route_search.hpp).
#include "route_search.hpp"

#include <algorithm>

void RouteSearch::push(Entry entry) {
  queue_.push_back(entry);
  std::push_heap(queue_.begin(), queue_.end(), Later{});
}

// Queue the move of node `from` into `op` at second `start`.
void RouteSearch::offer(int from, int op, int start) {
  const Node& node = nodes_[static_cast<std::size_t>(from)];
  const Operation& here = train_->ops[static_cast<std::size_t>(node.op)];
  const Operation& there = train_->ops[static_cast<std::size_t>(op)];
  double paid = node.paid;
  const int served = node.start + here.duration;
  if (start > served) {
    const double extra = stay_cost(here, served, start);
    if (extra < 0) return;
    paid += extra;
  }
  paid += static_cast<double>(step_cost(*train_, op, start));
  const double f = std::max(start + there.to_go, there.exit_floor) +
                   static_cast<double>(there.least_later) + paid;
  const std::uint64_t mixed = (seed_ + static_cast<std::uint64_t>(op)) * 0x9E3779B97F4A7C15ULL;
  push({f, from, op, start, false, paid, static_cast<std::uint32_t>(mixed >> 32)});
}

double RouteSearch::enter_cost(int op, int start) const {
  double sum = 0;
  for (const Hold& hold : train_->ops[static_cast<std::size_t>(op)].holds) {
    const int end = least_end(op, start, hold);
    if (hard_) {
      if (!occupancy_.is_free(hold.track, start, end)) return -1;
    } else {
      sum += cost(hold.track, start, end, false);
    }
  }
  return sum;
}

// Waiting in `op` from second `from`, when it could have left, until `to`.
double RouteSearch::stay_cost(const Operation& op, int from, int to) const {
  double sum = 0;
  for (const Hold& hold : op.holds) {
    if (hard_) {
      if (!occupancy_.is_free(hold.track, from + 1 + hold.closed(), to + hold.closed())) return -1;
    } else {
      sum += cost(hold.track, from + 1 + hold.closed(), to + hold.closed(), true);
    }
  }
  return sum;
}

// An earlier arrival that can wait until `start` for no more than `paid` makes this one useless.
bool RouteSearch::dominated(int op, int start, double paid) const {
  const Operation& here = train_->ops[static_cast<std::size_t>(op)];
  for (const int label : labels_[static_cast<std::size_t>(op)]) {
    const Node& other = nodes_[static_cast<std::size_t>(label)];
    if (other.start > start || other.paid > paid) continue;
    if (here.holds.empty() || other.start == start) return true;
    const double extra = stay_cost(here, other.start + here.duration, start + here.duration);
    if (extra >= 0 && other.paid + extra <= paid) return true;
  }
  return false;
}

Plan RouteSearch::find(int train, bool hard, std::uint64_t tie_seed, double limit) {
  train_ = &problem_.trains[static_cast<std::size_t>(train)];
  hard_ = hard;
  seed_ = tie_seed;
  nodes_.clear();
  queue_.clear();
  if (labels_.size() < train_->ops.size()) labels_.resize(train_->ops.size());
  for (std::size_t i = 0; i < train_->ops.size(); ++i) labels_[i].clear();
  const int exit = static_cast<int>(train_->ops.size()) - 1;

  // A train can stand on a track from the start.
  const Operation& entry = train_->ops[0];
  double paid = enter_cost(0, entry.earliest);
  if (paid < 0) return {};
  paid += static_cast<double>(step_cost(*train_, 0, entry.earliest));
  nodes_.push_back({0, entry.earliest, -1, paid});
  int current = 0;
  while (true) {
    if (current >= 0) {
      ++expansions_;
      if (clock_ != nullptr && expansions_ % 64 == 0 && clock_->seconds() > until_) return {};
      const Node node = nodes_[static_cast<std::size_t>(current)];
      if (node.op == exit) break;
      const Operation& op = train_->ops[static_cast<std::size_t>(node.op)];
      for (const int next : op.next) {
        offer(current, next,
              std::max(node.start + op.duration,
                       train_->ops[static_cast<std::size_t>(next)].earliest));
      }
      current = -1;
    }
    if (queue_.empty() || queue_.front().f >= limit) return {};
    std::pop_heap(queue_.begin(), queue_.end(), Later{});
    Entry entry = queue_.back();
    queue_.pop_back();
    const Operation& op = train_->ops[static_cast<std::size_t>(entry.op)];
    if (!entry.charged) {
      int later = -1;
      for (const Hold& hold : op.holds) {
        const int free = occupancy_.next_release(hold.track, entry.start);
        if (free >= 0 && free < kForever && (later < 0 || free < later)) later = free;
      }
      if (later >= 0) offer(entry.from, entry.op, later);
      const double extra = enter_cost(entry.op, entry.start);
      if (extra < 0) continue;
      if (extra > 0) {
        if (dominated(entry.op, entry.start, entry.paid + extra)) continue;
        entry.charged = true;
        entry.paid += extra;
        entry.f += extra;
        push(entry);
        continue;
      }
    }
    if (dominated(entry.op, entry.start, entry.paid)) continue;
    current = static_cast<int>(nodes_.size());
    nodes_.push_back({entry.op, entry.start, entry.from, entry.paid});
    labels_[static_cast<std::size_t>(entry.op)].push_back(current);
  }
  Plan plan;
  for (int i = current; i >= 0; i = nodes_[static_cast<std::size_t>(i)].parent) {
    plan.push_back({nodes_[static_cast<std::size_t>(i)].op, nodes_[static_cast<std::size_t>(i)].start});
  }
  std::reverse(plan.begin(), plan.end());
  return plan;
}
