// PpsSolver: clearing a swap cell and finding the nearest empty cells.
//
// Purpose:
//   Before two agents swap at a cell of degree three or more, two of its
//   neighbours must be free for the evacuation moves. clear() tries, in the
//   reference implementation's order: (1) free neighbours, (2) pushing the
//   agents on them away, (3) moving one blocking agent through the swap cell
//   while the pair steps aside. closest_empty() lists the empty cells nearest
//   to an agent, used when its own path is blocked.
//
// Inputs:
//   A running swap, or an agent.
//
// Outputs:
//   clear(): true when the swap can start (its phase changes); closest_empty():
//   the empty cells at the smallest distance.
//
// Example:
//   if (clear(s)) swap_primitives(s);

#include <deque>
#include <unordered_map>

#include "pps/pps_solver.hpp"

namespace rail_recovery::pps {

bool PpsSolver::clear(Swap* s) {
  const int high = s->agents[0];
  const int low = s->agents[1];
  const int target = s->esv[0];
  const Cells around = grid_.neighbours(target);
  const int low_pos = pos_[low];
  int evac_h = -1;
  int evac_l = -1;

  for (const int v : around) {  // case 1: free neighbours
    if (v == low_pos || !free_cell(v)) continue;
    if (evac_h < 0) {
      evac_h = v;
    } else {
      evac_l = v;
      s->phase = Phase::kEvacH;
      break;
    }
  }

  if (evac_l < 0) {  // case 2: push the agents on them away
    for (const int v : around) {
      if (contains(locked_, v) || v == low_pos || v == evac_h) continue;
      const int a = occupant(v);
      if (a < 0) continue;
      history_.push_back(high);
      history_.push_back(low);
      if (push(a, Cells{evac_h}, true) != Res::kSuccess) continue;
      if (evac_h < 0) {
        evac_h = v;
      } else {
        evac_l = v;
        s->phase = Phase::kEvacH;
        break;
      }
    }
  }

  if (evac_h >= 0 && evac_l < 0) {  // case 3: move one blocking agent through
    for (const int v : around) {
      if (contains(locked_, v) || v == low_pos) continue;
      const int a3 = occupant(v);
      if (a3 < 0 || contains(moved_, a3)) continue;
      if (in_swap(a3) && !check_priority(s, swap_of(a3))) continue;
      int a3_target = -1;
      for (const int u : grid_.neighbours(evac_h)) {
        if (u == target || u == pos_[a3]) continue;
        a3_target = u;
        break;
      }
      if (a3_target < 0) continue;
      const Cells pi = grid_.path(evac_h, a3_target, Cells{low_pos});
      if (pi.size() < 2) continue;  // no path
      goal_[high] = pos_[low];      // temporary goals
      for (const int u : grid_.neighbours(low_pos)) {
        if (u == a3_target || u == target) continue;
        goal_[low] = u;
        if (push(low, Cells{a3_target, target, evac_h}, true) != Res::kSuccess) continue;
        if (in_swap(a3)) {  // the swap a3 belonged to is resolved
          Swap* t = swap_of(a3);
          done_swaps_.push_back(t);
          for (const int b : t->agents) {
            goal_[b] = final_goal_[b];
            tmp_goal_[b] = 0;
            if (b != a3) pushers_.push_back(b);
          }
        }
        erase_one(at_goal_, a3);
        push(high, true);  // to the low agent's cell
        goal_[a3] = pi[1];
        tmp_goal_[a3] = 1;
        to_swap_.push_back(a3);
        s->agents.push_back(a3);
        s->phase = Phase::kClearing;
        push(a3, true);  // to the swap cell
        evac_l = pos_[a3];
        break;
      }
      goal_[low] = final_goal_[low];
      goal_[high] = final_goal_[high];
      if (evac_l >= 0) break;
    }
  }

  if (s->phase == Phase::kEvacH) {
    s->target = pos_[high];
    s->origin = pos_[low];
    s->evac_h = evac_h;
    s->evac_l = evac_l;
    for (const int cell : {s->target, s->origin, s->evac_h, s->evac_l}) locked_.push_back(cell);
    return true;
  }
  if (s->phase == Phase::kClearing) {
    s->area = {pos_[high], pos_[low], evac_l};
    return true;
  }
  return false;
}

Cells PpsSolver::closest_empty(int c) {
  Cells found;
  std::unordered_map<int, int> depth{{pos_[c], 0}};
  std::deque<int> queue{pos_[c]};
  int best = -1;
  while (!queue.empty()) {
    const int v = queue.front();
    queue.pop_front();
    const int d = depth[v];
    if (best >= 0 && d > best) break;
    if (occupant(v) < 0) {
      best = d;
      found.push_back(v);
    }
    for (const int m : grid_.neighbours(v)) {
      if (depth.emplace(m, d + 1).second) queue.push_back(m);
    }
  }
  return found;
}

}  // namespace rail_recovery::pps
