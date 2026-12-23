// gap_search.cpp
//
// Purpose:
//   Implement GapSearch: A* over (state, gap in the use of its cell).
//
// Inputs:
//   See gap_search.hpp.
//
// Outputs:
//   The steps of the cheapest route found.
//
// Example:
//   const auto& route = search.find(task, 0);  // disturbs nobody

#include "rail_recovery/ordering/gap_search.hpp"

#include <algorithm>

namespace rail_recovery {
namespace {
constexpr int kNone = OrderGraph::kNone;
constexpr int kNever = 1 << 29;
}  // namespace

int GapSearch::closes(int cell, int after) const {
  if (cell < 0) return kNever;
  const int next = graph_.user_behind(cell, after);
  return next >= 0 ? graph_.time(next) : kNever;
}

void GapSearch::offer(const Hop& hop) {
  const int to_go = (*task_->distances)[static_cast<std::size_t>(hop.state)];
  if (to_go == kUnreachable) return;
  heap_.push_back({hop.start + to_go + hop.paid, hop});
  std::push_heap(heap_.begin(), heap_.end(), Later{});
}

// Later gaps follow when the one offered here has been looked at.
void GapSearch::enter(int from, int state, int after) {
  const Hop hop = hops_[static_cast<std::size_t>(from)];
  const int own_cell = hop.state >= 0 ? state_cell(hop.state) : kNone;
  const int cell = state_cell(state);
  const int ready = hop.start + (from == 0 ? leave_after_ : 1);
  const int next = own_cell >= 0 ? graph_.user_behind(own_cell, hop.after) : kNone;
  const int close = next >= 0 ? graph_.time(next) : kNever;
  while (true) {
    const int start = std::max(ready, after >= 0 ? graph_.time(after + 1) + clearance_ : 0);
    if (start > close + push_) return;
    const int pushed = start > close ? next : hop.pushed;
    // Ahead of a pushed train here and behind it further on would be a deadlock.
    const bool circle = pushed >= 0 && after > pushed &&
                        graph_.train_of(after) == graph_.train_of(pushed);
    // The train ahead comes straight into the cell this one leaves: they would swap places.
    const bool swap = after >= 0 && next == after + 1;
    if (!circle && !swap && start + 1 <= closes(cell, after) + push_) {
      offer({state, after, start, from, hop.paid + std::max(0, start - close), pushed});
      return;
    }
    after = graph_.user_behind(cell, after);
    if (after < 0) return;
  }
}

bool GapSearch::first_visit(const Hop& hop) {
  const std::size_t state = static_cast<std::size_t>(hop.state);
  if (round_[state] != current_round_) {
    round_[state] = current_round_;
    seen_[state].clear();
  }
  std::vector<int>& gaps = seen_[state];
  if (std::find(gaps.begin(), gaps.end(), hop.after) != gaps.end()) return false;
  gaps.push_back(hop.after);
  return true;
}

const std::vector<RouteStep>& GapSearch::find(const TrainTask& task, int push, int clearance) {
  task_ = &task;
  push_ = push;
  clearance_ = clearance;
  leave_after_ = std::max(task.earliest_move_time, task.start_time + 1) - task.start_time;
  ++current_round_;
  hops_.clear();
  heap_.clear();
  route_.clear();
  const auto expand = [&](int from) {
    const Hop hop = hops_[static_cast<std::size_t>(from)];
    const int ready = hop.start + (from == 0 ? leave_after_ : 1);
    // Where the train ahead went next is a good place to start looking.
    const int near = hop.after >= 0 ? hop.after + 1 : kNone;
    const auto step = [&](int state) {
      enter(from, state, graph_.last_gone(state_cell(state), ready, near));
    };
    if (hop.state < 0) {
      step(task.start_state);
    } else {
      for (const int state : rails_.successors(hop.state)) step(state);
    }
  };
  // The first node is fixed. A train on the map is the first user of its cell.
  hops_.push_back({task.off_map ? kNone : task.start_state, kNone, task.start_time, kNone, 0,
                   kNone});
  expand(0);
  while (!heap_.empty()) {
    std::pop_heap(heap_.begin(), heap_.end(), Later{});
    const Hop hop = heap_.back().hop;
    heap_.pop_back();
    const int behind = graph_.user_behind(state_cell(hop.state), hop.after);
    if (behind >= 0) enter(hop.parent, hop.state, behind);
    if (!first_visit(hop)) continue;
    const int here = static_cast<int>(hops_.size());
    hops_.push_back(hop);
    if (state_cell(hop.state) != task.target_cell) {
      expand(here);
      continue;
    }
    route_.push_back({kNone, hop.start + 1, kNone});  // leaves the map
    for (int i = here; i >= 0; i = hops_[static_cast<std::size_t>(i)].parent) {
      const Hop& step = hops_[static_cast<std::size_t>(i)];
      route_.push_back({step.state, step.start, step.after});
    }
    std::reverse(route_.begin(), route_.end());
    break;
  }
  return route_;
}

}  // namespace rail_recovery
