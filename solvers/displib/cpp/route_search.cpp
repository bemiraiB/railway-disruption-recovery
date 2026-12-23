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
  if (here.track >= 0 && start > served) {
    if (hard_) {
      if (!occupancy_.is_free(here.track, served + 1, start)) return;
    } else {
      paid += occupancy_.charge(here.track, served + 1, start);
    }
  }
  const double f = std::max(start + there.to_go, there.exit_floor) + paid;
  const std::uint64_t mixed = (seed_ + static_cast<std::uint64_t>(op)) * 0x9E3779B97F4A7C15ULL;
  push({f, from, op, start, false, paid, static_cast<std::uint32_t>(mixed >> 32)});
}

// An earlier arrival that can wait until `start` for no more than `paid` makes this one useless.
bool RouteSearch::dominated(int op, int start, double paid) const {
  const Operation& here = train_->ops[static_cast<std::size_t>(op)];
  for (const int label : labels_[static_cast<std::size_t>(op)]) {
    const Node& other = nodes_[static_cast<std::size_t>(label)];
    if (other.start > start || other.paid > paid) continue;
    if (here.track < 0 || other.start == start) return true;
    const int a = other.start + here.duration + 1;
    const int b = start + here.duration;
    if (hard_ ? occupancy_.is_free(here.track, a, b)
              : other.paid + occupancy_.charge(here.track, a, b) <= paid) {
      return true;
    }
  }
  return false;
}

Plan RouteSearch::find(int train, bool hard, std::uint64_t tie_seed) {
  train_ = &problem_.trains[static_cast<std::size_t>(train)];
  hard_ = hard;
  seed_ = tie_seed;
  nodes_.clear();
  queue_.clear();
  if (labels_.size() < train_->ops.size()) labels_.resize(train_->ops.size());
  for (std::size_t i = 0; i < train_->ops.size(); ++i) labels_[i].clear();
  const int exit = static_cast<int>(train_->ops.size()) - 1;

  nodes_.push_back({0, train_->ops[0].earliest, -1, 0.0});
  int current = 0;
  while (true) {
    if (current >= 0) {
      ++expansions_;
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
    if (queue_.empty()) return {};
    std::pop_heap(queue_.begin(), queue_.end(), Later{});
    Entry entry = queue_.back();
    queue_.pop_back();
    const Operation& op = train_->ops[static_cast<std::size_t>(entry.op)];
    if (!entry.charged) {
      if (op.track >= 0) {
        const int later = occupancy_.next_release(op.track, entry.start);
        if (later >= 0) offer(entry.from, entry.op, later);
        if (hard_) {
          if (!occupancy_.is_free(op.track, entry.start, entry.start + op.duration)) continue;
        } else {
          const double cost =
              occupancy_.charge(op.track, entry.start, entry.start + op.duration);
          if (cost > 0) {
            if (dominated(entry.op, entry.start, entry.paid + cost)) continue;
            entry.charged = true;
            entry.paid += cost;
            entry.f += cost;
            push(entry);
            continue;
          }
        }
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
