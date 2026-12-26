// PpsGraph: grid shortest paths for Parallel Push and Swap.
//
// Purpose:
//   A* search with the Manhattan heuristic over a heading-free grid, with the
//   reference implementation's path cache: every path found without forbidden
//   cells is stored with all its suffixes, later searches reuse a stored path
//   from any cell they reach (when it avoids the forbidden cells) and use
//   stored lengths as exact heuristic values. Ties go to the larger g.
//
// Inputs:
//   A heading-free RailGraph; start, goal and forbidden cells.
//
// Outputs:
//   Paths as cell lists (start and goal included) and path lengths.
//
// Example:
//   PpsGraph grid(graph);
//   Cells p = grid.path(0, 9);

#include <algorithm>
#include <cstdlib>
#include <queue>
#include <unordered_set>

#include "pps/pps_solver.hpp"

namespace rail_recovery::pps {
namespace {

struct Node {
  int cell;
  int g;
  int f;
  int parent;  // index into the node list, -1 for the start
};

struct Entry {
  int f;
  int g;
  int node;
  bool operator<(const Entry& o) const {  // max-heap order: smallest f, then largest g
    if (f != o.f) return f > o.f;
    return g < o.g;
  }
};

}  // namespace

PpsGraph::PpsGraph(const RailGraph& graph) : graph_(graph), cells_(graph.num_cells()) {
  for (int cell = 0; cell < graph.num_cells(); ++cell) {
    if (graph.cell_neighbours(cell).size() >= 3) intersections_.push_back(cell);
  }
}

int PpsGraph::manhattan(int a, int b) const {
  const int w = graph_.width();
  return std::abs(a / w - b / w) + std::abs(a % w - b % w);
}

void PpsGraph::remember(const Cells& path) {
  if (path.empty()) return;
  // Register the path and its suffixes down to three cells (as the reference does).
  for (std::size_t from = 0;; ++from) {
    known_.emplace(key(path[from], path.back()), Cells(path.begin() + from, path.end()));
    if (path.size() - from <= 3) break;
  }
}

Cells PpsGraph::path(int s, int g, const Cells& forbidden) {
  const bool restricted = !forbidden.empty();
  if (!restricted) {
    auto known = known_.find(key(s, g));
    if (known != known_.end()) return known->second;
  }
  std::vector<Node> nodes{{s, 0, manhattan(s, g), -1}};
  std::priority_queue<Entry> open;
  open.push({nodes[0].f, 0, 0});
  std::unordered_map<int, int> searched{{s, 0}};
  std::unordered_set<int> closed;
  int found = -1;
  while (!open.empty()) {
    const Entry top = open.top();
    Node& n = nodes[top.node];
    if (closed.count(n.cell) || top.f != n.f || top.g != n.g) {
      open.pop();  // an outdated heap entry
      continue;
    }
    if (n.cell == g) {
      found = top.node;
      break;
    }
    auto known = known_.find(key(n.cell, g));
    if (known != known_.end()) {
      const Cells& tail = known->second;
      const bool usable = !restricted || std::none_of(tail.begin(), tail.end(), [&](int c) {
        return contains(forbidden, c);
      });
      if (usable) {
        int last = top.node;
        for (std::size_t i = 1; i < tail.size(); ++i) {
          nodes.push_back({tail[i], 0, 0, last});
          last = static_cast<int>(nodes.size()) - 1;
        }
        found = last;
        break;
      }
    }
    open.pop();
    closed.insert(n.cell);
    const int ng = n.g + 1;
    const int parent = top.node;
    for (const int m : neighbours(nodes[parent].cell)) {
      if (restricted && contains(forbidden, m)) continue;
      if (closed.count(m)) continue;
      int f = ng + manhattan(m, g);
      auto hint = known_.find(key(m, g));
      if (hint != known_.end()) f = ng + static_cast<int>(hint->second.size()) - 1;
      auto seen = searched.find(m);
      if (seen == searched.end()) {
        nodes.push_back({m, ng, f, parent});
        const int index = static_cast<int>(nodes.size()) - 1;
        searched.emplace(m, index);
        open.push({f, ng, index});
      } else if (nodes[seen->second].f > f) {
        Node& l = nodes[seen->second];
        l.g = ng;
        l.f = f;
        l.parent = parent;
        open.push({f, ng, seen->second});
      }
    }
  }
  Cells result;
  if (found < 0) return result;
  for (int i = found; i >= 0; i = nodes[i].parent) result.push_back(nodes[i].cell);
  std::reverse(result.begin(), result.end());
  if (!restricted) remember(result);
  return result;
}

int PpsGraph::distance(int s, int g) {
  if (s == g) return 0;
  auto it = distances_.find(key(s, g));
  if (it != distances_.end()) return it->second;
  const int d = static_cast<int>(path(s, g).size()) - 1;
  distances_.emplace(key(s, g), d);
  return d;
}

}  // namespace rail_recovery::pps
