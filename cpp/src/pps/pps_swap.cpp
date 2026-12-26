// PpsSolver: the life cycle of a swap in Parallel Push and Swap.
//
// Purpose:
//   Two agents whose shortest paths depend on each other become a swap: the
//   nearer one leads both to a cell of degree three or more, the neighbourhood
//   is cleared, and three swap primitives exchange them. This file sets swaps
//   up, runs them, picks a new swap cell when one cannot be cleared, and holds
//   the priority and validity checks between swaps.
//
// Inputs:
//   The solver state (positions, goals, running swaps).
//
// Outputs:
//   Changes positions, goals, tasks and the lists of pushers and swaps.
//
// Example:
//   // Called by PpsSolver::update() and PpsSolver::feasible().
//   setup_swap(c, a);

#include <algorithm>

#include "pps/pps_solver.hpp"

namespace rail_recovery::pps {

void PpsSolver::close_task(int a) {  // the reference's assign(task) + releaseTask()
  if (task_goal_[a] >= 0) {
    task_goal_[a] = -1;
    --open_tasks_;
  }
}

void PpsSolver::reset_goal(int a) {
  tmp_goal_[a] = 0;
  close_task(a);
  goal_[a] = final_goal_[a];
}

bool PpsSolver::depend(const Cells& a, const Cells& b) const {
  if (a.empty() || b.empty()) return false;
  if (contains(a, b.front()) && contains(a, b.back())) return true;  // cond (a)
  return contains(a, b.front()) && contains(b, a.front());          // cond (b)
}

bool PpsSolver::in_swap(int a) const {
  for (const auto& s : swaps_) {
    if (contains(done_swaps_, s.get())) continue;
    if (contains(s->agents, a)) return true;
  }
  return false;
}

Swap* PpsSolver::swap_of(int a) const {
  for (const auto& s : swaps_) {
    if (contains(s->agents, a)) return s.get();
  }
  return nullptr;
}

bool PpsSolver::check_priority(const Swap* c, const Swap* a) const {
  if (c == nullptr || a == nullptr) return false;
  if (static_cast<int>(a->phase) >= static_cast<int>(Phase::kClearing)) return false;
  return c->id <= a->id;
}

bool PpsSolver::valid_pusher(int a) const {
  return contains(pushers_, a) && !contains(to_swap_, a);
}

bool PpsSolver::valid_swap(Swap* s) {
  if (contains(done_swaps_, s)) return false;  // resolved by another swap this step
  if (static_cast<int>(s->phase) >= static_cast<int>(Phase::kEvacH)) return true;
  const int high = s->agents[0];
  const int low = s->agents[1];
  const Cells& around = grid_.neighbours(pos_[high]);
  const bool low_next = contains(around, pos_[low]);
  const bool third_next = s->agents.size() < 3 || contains(around, pos_[s->agents[2]]);
  const Cells ph = grid_.path(pos_[high], goal_[high]);
  const Cells pl = grid_.path(pos_[low], goal_[low]);
  if (low_next && third_next && (depend(ph, pl) || depend(pl, ph))) return true;
  add_done_swap(s);  // the two have separated
  return false;
}

void PpsSolver::add_done_swap(Swap* s) {
  done_swaps_.push_back(s);
  if (s->agents.size() == 3) reset_goal(s->agents[2]);
  for (const int a : s->agents) {
    if (!contains(pushers_, a)) pushers_.push_back(a);
  }
}

Res PpsSolver::swap(Swap* s) {
  if (s->phase == Phase::kEvacH || s->phase == Phase::kEvacL || s->phase == Phase::kSwapDone) {
    swap_primitives(s);
    return Res::kSuccess;
  }
  if (s->esv.empty()) return Res::kFail;
  const int high = s->agents[0];
  const int low = s->agents[1];
  const int target = s->esv[0];
  if (s->agents.size() == 2) {  // l.1
    if (pos_[high] != target) {  // l.2
      push(s);                    // l.3
    } else if (clear(s)) {        // l.7, the swap starts
      if (s->phase != Phase::kClearing) swap_primitives(s);  // l.6
    } else if (find_new_vertex(s) == Res::kSuccess) {
      swap(s);
    } else {  // wait, to avoid collisions
      moved_.push_back(high);
      moved_.push_back(low);
    }
    return Res::kSuccess;
  }
  const int a = s->agents[2];  // l.10, the agent cleared out of the way
  const Res attempt = push(a, s->area, true);  // l.11
  if (attempt == Res::kFail) {  // l.12
    s->agents.pop_back();       // l.13
    reset_goal(a);
    pushers_.push_back(a);
    s->phase = Phase::kGoTarget;
    return find_new_vertex(s);  // l.14
  }
  if (attempt == Res::kSuccess) {
    if (pos_[a] == goal_[a]) {
      s->agents.pop_back();  // l.17
      reset_goal(a);
      to_push_.push_back(a);
      s->phase = Phase::kGoTarget;
      swap(s);
    } else {
      push(s);  // l.18
    }
  }
  return Res::kSuccess;  // l.19
}

Res PpsSolver::find_new_vertex(Swap* s) {
  if (s->esv.empty()) return Res::kFail;
  for (const auto& t : swaps_) {  // only the highest swap may move on
    if (t->id == s->id) continue;
    if (!check_priority(s, t.get())) return Res::kPause;
  }
  s->esv.erase(s->esv.begin());
  if (s->esv.empty()) return Res::kFail;
  const int a0 = s->agents[0];
  const int a1 = s->agents[1];
  const int v = s->esv[0];
  if (grid_.distance(pos_[a0], v) <= grid_.distance(pos_[a1], v)) {
    s->agents = {a0, a1};
  } else {
    s->agents = {a1, a0};
  }
  return Res::kSuccess;
}

void PpsSolver::swap_primitives(Swap* s) {
  const int high = s->agents[0];
  const int low = s->agents[1];
  if (contains(moved_, high) || contains(moved_, low)) {
    moved_.push_back(high);
    moved_.push_back(low);
    return;
  }
  switch (s->phase) {
    case Phase::kEvacH:
      set_node(high, s->evac_h);
      set_node(low, s->target);
      s->phase = Phase::kEvacL;
      break;
    case Phase::kEvacL:
      set_node(high, s->target);
      set_node(low, s->evac_l);
      s->phase = Phase::kSwapDone;
      break;
    case Phase::kSwapDone:
      set_node(high, s->origin);
      set_node(low, s->target);
      finish_swap(s);
      break;
    default:
      break;
  }
  moved_.push_back(high);
  moved_.push_back(low);
}

void PpsSolver::finish_swap(Swap* s) {
  for (const int cell : {s->target, s->origin, s->evac_h, s->evac_l}) erase_one(locked_, cell);
  to_push_.push_back(s->agents[0]);
  to_push_.push_back(s->agents[1]);
  done_swaps_.push_back(s);
}

void PpsSolver::setup_swap(int c, int a) {
  if (grid_.intersections().empty()) {  // no cell to swap in: PPS cannot solve this map
    ok_ = false;
    return;
  }
  Cells sorted = grid_.intersections();  // l.14, nearest swap cells first
  const int from = pos_[c];
  std::stable_sort(sorted.begin(), sorted.end(), [&](int v1, int v2) {
    return grid_.manhattan(from, v1) < grid_.manhattan(from, v2);
  });
  const int v = sorted[0];
  Agents pair = grid_.distance(pos_[c], v) <= grid_.distance(pos_[a], v) ? Agents{c, a}
                                                                         : Agents{a, c};
  auto s = std::make_unique<Swap>();
  s->id = next_id_++;
  s->agents = pair;
  s->low_origin = pos_[a];
  s->esv = std::move(sorted);
  Swap* raw = s.get();
  to_swap_.push_back(c);
  to_swap_.push_back(a);
  swaps_.push_back(std::move(s));
  swap(raw);
}

}  // namespace rail_recovery::pps
