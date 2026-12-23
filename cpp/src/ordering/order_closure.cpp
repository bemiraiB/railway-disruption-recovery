// order_closure.cpp
//
// Purpose:
//   Move one train past another without a deadlock. Turning a single order usually closes a
//   circle: on single track, a train that goes first in one cell must go first in all cells up
//   to the next passing place. The job-insertion closure (Groeflin and Klinkert, 2007; Buergy,
//   2017) finds every order of the moved train that must turn as well.
//
// Inputs:
//   A use of the moved train and the use of another train that it has to pass.
//
// Outputs:
//   The changed orders in the graph; the caller runs settle().
//
// Example:
//   graph.pass(use, graph.user_before(use), /*ahead=*/true);

#include <algorithm>

#include "rail_recovery/ordering/order_graph.hpp"

namespace rail_recovery {

// `use` of the moved train has to pass `other`: remember the furthest one.
void OrderGraph::aim(int use, int other, bool ahead) {
  int& now = node_[at(use)].target;
  if (now >= 0) {
    const std::int64_t current = node_[at(now)].rank;
    const std::int64_t wanted = node_[at(other)].rank;
    if (ahead ? current <= wanted : current >= wanted) return;
  }
  now = other;
  pending_.push_back(use);
}

// Works through pending_: from each passed train, follow what depends on it. Where that leads
// back to the moved train, the order there has to turn too.
void OrderGraph::close_circles(int train, bool ahead) {
  std::vector<int>& stack = queue_;
  for (std::size_t k = 0; k < pending_.size(); ++k) {
    const int mine = pending_[k];
    const int limit = ahead ? mine + 1 : mine;  // steps up to (or from) here close a circle
    const std::int64_t bound = node_[at(limit)].rank;
    const auto visit = [&](int node) {
      Node& n = node_[at(node)];
      if (n.train == train || (ahead ? n.rank > bound : n.rank < bound)) return;
      if (n.mark >= 0 && (ahead ? n.mark >= limit : n.mark <= limit)) return;
      if (n.mark < 0) marked_.push_back(node);
      n.mark = limit;
      stack.push_back(node);
    };
    // The next user in one direction that is neither the moved train nor the same train.
    const auto next_other = [&](int use) {
      int next = use;
      do {
        next = ahead ? node_[at(next)].behind : node_[at(next)].before;
      } while (next >= 0 && train_of(next) == train);
      return next >= 0 && train_of(next) != train_of(use) ? next : kNone;
    };
    stack.clear();
    const int passed_first = node_[at(mine)].target;
    visit(ahead ? passed_first : passed_first + 1);
    while (!stack.empty()) {
      const int node = stack.back();
      stack.pop_back();
      const int use = ahead ? ending(node) : (cell(node) >= 0 ? node : kNone);
      if (use >= 0) {
        const std::int64_t rank = node_[at(use)].rank;
        for (int u = own_uses_[at(cell(use))]; u >= 0; u = node_[at(u)].degree) {
          const std::int64_t own = node_[at(u)].rank;
          if (ahead ? (u <= limit && own > rank) : (u + 1 >= limit && own < rank)) {
            aim(u, use, ahead);
          }
        }
        const int next = next_other(use);
        if (next >= 0) visit(ahead ? next : next + 1);
      }
      if (ahead && node != last(train_of(node))) visit(node + 1);
      if (!ahead && !is_first(node)) visit(node - 1);
    }
  }
  for (const int node : marked_) node_[at(node)].mark = kNone;
  marked_.clear();
}

void OrderGraph::pass(int use, int other, bool ahead) {
  const int train = train_of(use);
  // `degree` is free outside reorder() and links the uses of the moved train in one cell.
  for (int node = first(train); node <= last(train); ++node) {
    if (cell(node) < 0) continue;
    int& list = own_uses_[at(cell(node))];
    node_[at(node)].degree = list;
    list = node;
  }
  pending_.clear();
  aim(use, other, ahead);
  close_circles(train, ahead);
  std::vector<int> moved;
  for (int node = first(train); node <= last(train); ++node) {
    if (cell(node) < 0) continue;
    own_uses_[at(cell(node))] = kNone;
    if (node_[at(node)].target >= 0) moved.push_back(node);
  }
  for (const int node : moved) unlink(node);
  if (!ahead) std::reverse(moved.begin(), moved.end());
  for (const int node : moved) {
    const int neighbour = node_[at(node)].target;
    node_[at(node)].target = kNone;
    link(node, ahead ? node_[at(neighbour)].before : neighbour);
  }
}

}  // namespace rail_recovery
