// Internal state of the Parallel Push and Swap solver.
//
// Purpose:
//   Declare the grid helper (shortest paths with a path cache, as in the
//   reference implementation) and the solver class shared by the pps_*.cpp
//   files. The control flow follows Keisuke Okumura's MIT-licensed PPS
//   (Sajid, Luna and Bekris, 2012); comments "l.N" refer to lines of the
//   paper's pseudo-code, as in that implementation.
//
// Inputs:
//   A heading-free RailGraph, start and goal cells, a time limit.
//
// Outputs:
//   PpsSolver::solve() and PpsSolver::histories(): every agent's cell at every
//   time step.
//
// Example:
//   PpsGraph grid(graph);
//   PpsSolver solver(grid, starts, goals);
//   bool solved = solver.solve(10.0);

#pragma once

#include <memory>
#include <unordered_map>
#include <vector>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery::pps {

using Cells = std::vector<int>;
using Agents = std::vector<int>;

// Grid shortest paths. Paths found without forbidden cells are cached, and every suffix of a
// cached path is cached too, exactly like the reference implementation.
class PpsGraph {
 public:
  explicit PpsGraph(const RailGraph& graph);
  int num_cells() const { return static_cast<int>(cells_); }
  const Cells& neighbours(int cell) const { return graph_.cell_neighbours(cell); }
  int manhattan(int a, int b) const;
  // Shortest path from `s` to `g` (both included) avoiding `forbidden`; empty if none.
  Cells path(int s, int g, const Cells& forbidden = {});
  int distance(int s, int g);  // path length, cached
  const Cells& intersections() const { return intersections_; }

 private:
  long long key(int s, int g) const { return static_cast<long long>(s) * cells_ + g; }
  void remember(const Cells& path);

  const RailGraph& graph_;
  long long cells_;
  Cells intersections_;  // cells of degree >= 3
  std::unordered_map<long long, Cells> known_;
  std::unordered_map<long long, int> distances_;
};

enum class Res { kSuccess, kFail, kPause };
enum class Phase { kGoTarget = 0, kClearing = 1, kEvacH = 2, kEvacL = 3, kSwapDone = 4 };

struct Swap {
  int id;
  Agents agents;        // [high, low] priority, plus a third agent while clearing
  int low_origin;       // where the low agent started
  Cells esv;            // candidate swap cells, nearest first
  int target = -1;      // swap cell (degree >= 3)
  int origin = -1;      // low agent's cell when the swap starts
  int evac_h = -1;      // evacuation cell of the high agent
  int evac_l = -1;      // evacuation cell of the low agent
  Cells area;           // swap area while clearing (case 3)
  Phase phase = Phase::kGoTarget;
};

class PpsSolver {
 public:
  PpsSolver(PpsGraph& grid, const Cells& starts, const Cells& goals);
  bool solve(double max_seconds);
  const std::vector<Cells>& histories() const { return hist_; }

 private:
  // pps_solver.cpp: main loop, pushes, feasibility, moves
  void update();
  void step_problem();
  bool solved() const;
  Res push(int c, bool swap);
  Res push(int c, const Cells& t, bool swap);
  Res push(Swap* s);
  Res feasible(int c, const Cells& pi, const Cells& t, bool swap);
  Res feasible(Swap* s, const Cells& pi);
  Cells shortest(int c, int g, const Cells& t);
  void set_node(int a, int cell);
  void move(int a, const Cells& pi);
  void move(Swap* s, const Cells& pi);
  int occupant(int cell) const { return occupant_[cell]; }
  bool reserved(int cell) const;
  bool free_cell(int cell) const;

  // pps_swap.cpp: swap life cycle and checks
  Res swap(Swap* s);
  Res find_new_vertex(Swap* s);
  void swap_primitives(Swap* s);
  void finish_swap(Swap* s);
  void setup_swap(int c, int a);
  void add_done_swap(Swap* s);
  void close_task(int a);
  void reset_goal(int a);
  bool depend(const Cells& a, const Cells& b) const;
  bool in_swap(int a) const;
  Swap* swap_of(int a) const;
  bool check_priority(const Swap* c, const Swap* a) const;
  bool valid_pusher(int a) const;
  bool valid_swap(Swap* s);

  // pps_clear.cpp: clearing the swap cell's neighbourhood, empty cells
  bool clear(Swap* s);
  Cells closest_empty(int c);

  PpsGraph& grid_;
  int n_;
  Cells pos_, goal_, final_goal_;
  Cells task_goal_;          // goal of the agent's open task, or -1
  int open_tasks_ = 0;
  std::vector<char> tmp_goal_;
  Cells occupant_;           // agent on each cell, or -1
  std::vector<Cells> hist_;

  Agents pushers_, to_swap_, to_push_, moved_, at_goal_, history_;
  std::vector<std::unique_ptr<Swap>> swaps_;
  std::vector<Swap*> done_swaps_;
  Cells locked_;             // cells reserved by running swaps (L)
  bool ok_ = true;
  int next_id_ = 0;
};

template <typename T>
bool contains(const std::vector<T>& v, const T& x) {
  for (const T& y : v) {
    if (y == x) return true;
  }
  return false;
}

template <typename T>
void erase_one(std::vector<T>& v, const T& x) {
  for (auto it = v.begin(); it != v.end(); ++it) {
    if (*it == x) {
      v.erase(it);
      return;
    }
  }
}

}  // namespace rail_recovery::pps
