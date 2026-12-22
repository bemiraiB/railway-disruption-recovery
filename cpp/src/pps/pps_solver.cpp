// PpsSolver: the main loop, pushes and feasibility checks of Parallel Push and Swap.
//
// Purpose:
//   Run PPS step by step: every step, running swaps act first, then every
//   other agent tries to push itself one cell along its shortest path, pushing
//   blocking agents recursively; agents whose paths depend on each other start
//   a swap. Tasks follow the reference implementation: an agent that reaches
//   its goal closes its task, and an agent pushed off its goal opens a new one.
//   The plan is solved when no task is open and every agent is on its goal.
//
// Inputs:
//   A PpsGraph, start and goal cells, a time limit.
//
// Outputs:
//   Every agent's cell at every time step (histories()).
//
// Example:
//   PpsSolver solver(grid, {0, 5}, {5, 0});
//   if (solver.solve(10.0)) use(solver.histories());

#include <algorithm>
#include <chrono>

#include "pps/pps_solver.hpp"
#include "rail_recovery/push_and_swap.hpp"

namespace rail_recovery::pps {

PpsSolver::PpsSolver(PpsGraph& grid, const Cells& starts, const Cells& goals)
    : grid_(grid),
      n_(static_cast<int>(starts.size())),
      pos_(n_, -1),
      goal_(goals),
      final_goal_(goals),
      task_goal_(goals),
      open_tasks_(n_),
      tmp_goal_(n_, 0),
      occupant_(static_cast<std::size_t>(grid.num_cells()), -1),
      hist_(n_) {
  for (int a = 0; a < n_; ++a) {
    set_node(a, starts[a]);
    hist_[a].push_back(starts[a]);
  }
}

void PpsSolver::set_node(int a, int cell) {
  if (pos_[a] >= 0 && occupant_[pos_[a]] == a) occupant_[pos_[a]] = -1;
  pos_[a] = cell;
  occupant_[cell] = a;
}

bool PpsSolver::solved() const {
  if (open_tasks_ > 0) return false;
  for (int a = 0; a < n_; ++a) {
    if (pos_[a] != goal_[a]) return false;
  }
  return true;
}

bool PpsSolver::solve(double max_seconds) {
  const auto start = std::chrono::steady_clock::now();
  pushers_.clear();
  for (int a = 0; a < n_; ++a) pushers_.push_back(a);  // l.1
  at_goal_.clear();
  locked_.clear();
  while (!solved()) {  // l.2
    update();
    if (!ok_) return false;
    step_problem();
    const double used =
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    if (used > max_seconds) break;
  }
  return solved();
}

void PpsSolver::step_problem() {
  for (int a = 0; a < n_; ++a) {
    if (task_goal_[a] >= 0) {
      if (pos_[a] == task_goal_[a]) {  // task done; the goal stays
        task_goal_[a] = -1;
        --open_tasks_;
      }
    } else if (pos_[a] != goal_[a]) {  // pushed off its goal: a new task
      task_goal_[a] = goal_[a];
      ++open_tasks_;
    }
    hist_[a].push_back(pos_[a]);
  }
}

void PpsSolver::update() {
  moved_.clear();  // l.3
  const std::size_t running = swaps_.size();
  for (std::size_t i = 0; i < running && i < swaps_.size(); ++i) {  // l.4
    Swap* s = swaps_[i].get();
    history_.clear();
    if (valid_swap(s) && swap(s) == Res::kFail) {  // l.5
      ok_ = false;
      return;
    }
  }
  for (int p = 0; p < n_; ++p) {  // l.6, push
    history_.clear();
    if (valid_pusher(p)) push(p, false);  // l.8
  }
  for (int a = 0; a < n_; ++a) {  // goal check, l.9
    const bool there = pos_[a] == final_goal_[a];
    if (contains(at_goal_, a)) {
      if (!there) erase_one(at_goal_, a);
    } else if (there) {
      at_goal_.push_back(a);
    }
  }
  for (const int a : to_swap_) erase_one(pushers_, a);
  to_swap_.clear();
  for (const int a : to_push_) {
    if (!in_swap(a)) pushers_.push_back(a);
  }
  to_push_.clear();
  for (Swap* s : done_swaps_) {
    auto it = std::find_if(swaps_.begin(), swaps_.end(),
                           [s](const std::unique_ptr<Swap>& p) { return p.get() == s; });
    if (it != swaps_.end()) swaps_.erase(it);
  }
  done_swaps_.clear();
}

Cells PpsSolver::shortest(int c, int g, const Cells& t) {
  if (history_.empty()) return grid_.path(pos_[c], g, t);
  Cells forbidden = t;
  for (const int a : history_) forbidden.push_back(pos_[a]);
  return grid_.path(pos_[c], g, forbidden);
}

Res PpsSolver::push(int c, bool swap) { return push(c, Cells{}, swap); }

Res PpsSolver::push(int c, const Cells& t, bool swap) {
  if (contains(history_, c)) return Res::kFail;           // l.1
  if (contains(moved_, c)) return Res::kPause;            // l.2
  if (!swap && contains(at_goal_, c)) return Res::kPause;  // l.3
  erase_one(at_goal_, c);                                  // l.4
  Cells pi;
  Res attempt;
  if (tmp_goal_[c]) {  // l.5, a temporary goal while clearing (case 3)
    pi = grid_.path(pos_[c], goal_[c], t);  // l.6
    attempt = feasible(c, pi, t, swap);
  } else {
    pi = shortest(c, goal_[c], t);       // l.8
    attempt = feasible(c, pi, t, swap);  // l.9
    if (attempt == Res::kFail && !contains(to_swap_, c)) {  // l.12
      const Cells empty = closest_empty(c);
      if (!empty.empty()) {
        int best = empty[0];
        for (const int e : empty) {
          if (grid_.distance(e, goal_[c]) < grid_.distance(best, goal_[c])) best = e;
        }
        pi = shortest(c, best, t);           // l.15
        attempt = feasible(c, pi, t, swap);  // l.16
      }
    }
  }
  if (attempt == Res::kSuccess) {  // l.17, 18
    move(c, pi);
    moved_.push_back(c);
  }
  return attempt;
}

Res PpsSolver::push(Swap* s) {
  if (s->esv.empty()) return Res::kFail;
  int high = s->agents[0];
  int low = s->agents[1];
  const int target = s->esv[0];
  if (contains(moved_, high) || contains(moved_, low)) return Res::kPause;
  if (s->agents.size() == 2 &&
      grid_.distance(pos_[high], target) > grid_.distance(pos_[low], target)) {
    s->agents = {low, high};  // the nearer agent leads
    high = s->agents[0];
  }
  if (pos_[high] == target) return swap(s);
  const Cells pi = grid_.path(pos_[high], target);  // l.6
  const Res attempt = feasible(s, pi);
  if (attempt == Res::kSuccess) {
    move(s, pi);
    for (const int a : s->agents) moved_.push_back(a);
  }
  return attempt;
}

bool PpsSolver::reserved(int cell) const {
  for (const int a : moved_) {
    if (pos_[a] == cell) return true;
  }
  return false;
}

bool PpsSolver::free_cell(int cell) const { return occupant(cell) < 0 && !contains(locked_, cell); }

Res PpsSolver::feasible(int c, const Cells& pi, const Cells& t, bool swap) {
  if (pi.size() < 2) return Res::kFail;  // l.1
  const int v = pi[1];                   // l.2
  if (contains(moved_, c)) return Res::kFail;
  if (reserved(v) || contains(locked_, v)) return Res::kPause;  // l.3-6
  const int a = occupant(v);
  if (a < 0) return Res::kSuccess;  // l.23
  if (!swap) {  // l.10
    if (in_swap(a)) return Res::kFail;  // l.11
    const Cells mine = grid_.path(pos_[c], goal_[c]);  // l.12
    const Cells theirs = grid_.path(pos_[a], goal_[a]);  // l.13
    if (depend(mine, theirs)) {  // l.15
      setup_swap(c, a);          // l.16, 17
      return Res::kFail;         // l.18
    }
  } else if (in_swap(a)) {  // l.19, 20
    const int origin = history_.empty() ? c : history_[0];
    if (in_swap(origin) && !check_priority(swap_of(origin), swap_of(a))) return Res::kFail;
  }
  history_.push_back(c);
  return push(a, t, swap);  // l.24, recursive push
}

Res PpsSolver::feasible(Swap* s, const Cells& pi) {
  if (pi.size() < 2) return Res::kFail;
  const int v = pi[1];
  if (reserved(v) || contains(locked_, v)) return Res::kPause;
  const int a = occupant(v);
  if (a < 0) return Res::kSuccess;
  if (in_swap(a) && !check_priority(s, swap_of(a))) return Res::kFail;
  history_.push_back(s->agents[0]);
  history_.push_back(s->agents[1]);
  return push(a, true);
}

void PpsSolver::move(int a, const Cells& pi) {
  if (pi.size() >= 2) set_node(a, pi[1]);
}

void PpsSolver::move(Swap* s, const Cells& pi) {
  set_node(s->agents[0], pi[1]);
  set_node(s->agents[1], pi[0]);
}

}  // namespace rail_recovery::pps

namespace rail_recovery {

std::optional<std::vector<std::vector<int>>> push_and_swap(const RailGraph& graph,
                                                           const std::vector<int>& start_cells,
                                                           const std::vector<int>& goal_cells,
                                                           double max_seconds) {
  pps::PpsGraph grid(graph);
  pps::PpsSolver solver(grid, start_cells, goal_cells);
  if (!solver.solve(max_seconds)) return std::nullopt;
  std::vector<std::vector<int>> plans;
  for (std::size_t a = 0; a < goal_cells.size(); ++a) {
    const std::vector<int>& hist = solver.histories()[a];
    // Cut after the last arrival at the goal from another cell (as the reference does).
    std::size_t last = 0;
    for (std::size_t t = 1; t < hist.size(); ++t) {
      if (hist[t] == goal_cells[a] && hist[t - 1] != goal_cells[a]) last = t;
    }
    plans.emplace_back(hist.begin(), hist.begin() + static_cast<std::ptrdiff_t>(last) + 1);
  }
  return plans;
}

}  // namespace rail_recovery
