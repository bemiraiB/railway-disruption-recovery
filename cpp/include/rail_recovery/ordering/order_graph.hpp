// A plan as a graph of who goes first in every cell (an alternative graph).
//
// The alternative graph is the train-dispatching model of Mascis and Pacciarelli (EJOR, 2002).
// Every train has a chain of nodes, one per state of its route and one for leaving the map. A
// node's time is the longest path to it: a train enters a cell one step after its last move and
// not before the previous user of that cell has left. Turning one order therefore gives exact
// new times for all trains. A graph without a circle has no deadlock and no swap.
//
// Purpose:
//   Hold routes, orders and times; change them; undo a change; keep the best plan seen. Only
//   the part of the graph that a change touches is calculated again.
//
// Inputs:
//   One TrainTask per train and its clash-free Path.
//
// Outputs:
//   Total delay, node times and the best plan as Paths.
//
// Example:
//   OrderGraph graph(num_cells, tasks, paths);
//   const auto mark = graph.mark();
//   graph.pass(use, other, /*ahead=*/true);  // the train of `use` goes before `other`
//   if (!graph.settle()) graph.undo(mark);

#pragma once

#include <cstdint>
#include <limits>
#include <vector>

#include "rail_recovery/types.hpp"

namespace rail_recovery {

// What the order search needs to know about one train.
struct TrainTask {
  bool off_map = false;
  int start_state = -1;         // current state, or the entry state when off the map
  int start_time = 0;
  int earliest_move_time = 0;
  int target_cell = -1;
  int free_flow = 0;            // earliest arrival without other trains
  const std::vector<int>* distances = nullptr;  // RailGraph::distances_to(target_cell)
};

// One state of a new route and the user of its cell that the train follows (-1: the first).
struct RouteStep {
  int state;
  int time;
  int after;
};

class OrderGraph {
 public:
  static constexpr int kNone = -1;

  OrderGraph(int num_cells, const std::vector<TrainTask>& tasks, const std::vector<Path>& paths);

  // Trains that the constructor left out, because three or more trains rotate in a ring in the
  // given plan. The caller puts them back and then calls commit().
  const std::vector<int>& left_out() const { return left_out_; }

  // Nodes. A node with a cell is also a "use" of that cell; the next node ends the use.
  int num_trains() const { return static_cast<int>(base_.size()); }
  int first(int train) const { return base_[at(train)]; }
  int last(int train) const { return base_[at(train)] + length_[at(train)] - 1; }
  int train_of(int node) const { return node_[at(node)].train; }
  int time(int node) const { return node_[at(node)].time; }
  int ready(int node) const { return node_[at(node)].time + node_[at(node)].duration; }
  int cell(int node) const { return node_[at(node)].cell; }
  int user_before(int use) const { return node_[at(use)].before; }
  // The user of `cell` after `use`, or its first user for -1.
  int user_behind(int cell, int use) const {
    return use >= 0 ? node_[at(use)].behind : head_[at(cell)];
  }
  // The last user that has left `cell` by `time`, or -1. The search starts at `near`, a node
  // that may be a use of the cell, or else at the result of the last look-up.
  int last_gone(int cell, int time, int near);
  int room(int train) const { return room_[at(train)]; }
  int delay(int train) const { return node_[at(last(train))].time - 1 - tasks_[at(train)].free_flow; }

  // Changes. After them, settle() works out the new times.
  void pass(int use, int other, bool ahead);  // with every further order this forces
  void take_out(int train);
  bool put_back(int train, const std::vector<RouteStep>& route);  // false: route too long
  bool settle();  // false: deadlock, or the delay went above the limit
  void set_limit(long long limit) { limit_ = limit; }
  long long total_delay() const { return total_; }

  struct Mark {
    std::size_t log_size;
    std::size_t rank_log_size;
    long long total;
  };
  Mark mark() const { return {log_.size(), rank_log_.size(), total_}; }
  void undo(const Mark& mark);
  void commit();  // forget the log; remember the plan when it is the best
  std::vector<int> trains_made_later() const;  // by the changes in the log

  long long best_delay() const { return best_total_; }
  std::vector<Path> best_paths() const;
  void check() const;  // throws std::logic_error when a full recalculation disagrees

 private:
  // A node with all that recalculating its time needs, on one cache line.
  struct alignas(64) Node {
    int train = 0;
    // Undone when a move is rejected:
    int state = kNone;
    int cell = kNone;
    int time = 0;
    int duration = 1;
    int before = kNone;  // neighbours in the order of the cell
    int behind = kNone;
    // Scratch:
    int degree = 0;
    int mark = kNone;
    int target = kNone;
    int queued = 0;
    // Position in the topological order: every node stands after the nodes it depends on.
    // Also undone. Close to time * 2^24, so that a new route finds its place at once.
    std::int64_t rank = 0;
  };
  struct Change {
    int* where;
    int old;
  };
  struct BackEdge {
    std::int64_t span;
    int from;
    int to;
  };
  struct RankChange {
    int node;
    std::int64_t old;
  };
  struct BestNode {
    int state;
    int time;
  };

  static std::size_t at(int i) { return static_cast<std::size_t>(i); }
  void set(int& where, int value) {
    if (where == value) return;
    log_.push_back({&where, where});
    where = value;
  }
  int node_of(const int* where) const;  // node that a logged number belongs to, or -1
  bool in_route(int node) const { return node - first(train_of(node)) < length_[at(train_of(node))]; }
  bool is_first(int node) const { return node == first(train_of(node)); }
  // The use that ends at `node`, or -1.
  int ending(int node) const {
    return !is_first(node) && node_[at(node - 1)].cell >= 0 ? node - 1 : kNone;
  }
  // The node that must come before `node` because of the cell, or -1.
  int waits_for(int node) const {
    const Node& n = node_[at(node)];
    if (n.cell < 0 || n.before < 0 || train_of(n.before) == n.train) return kNone;
    return n.before + 1;
  }
  int earliest(int node) const;
  void set_rank(int node, std::int64_t rank) {
    rank_log_.push_back({node, node_[at(node)].rank});
    node_[at(node)].rank = rank;
  }
  // The user that waits for `node` to leave a cell, or -1.
  int waiting(int node) const {
    const int use = ending(node);
    const int next = use >= 0 ? node_[at(use)].behind : kNone;
    return next >= 0 && train_of(next) != train_of(use) ? next : kNone;
  }
  void link(int use, int before);
  void unlink(int use);
  bool reorder();
  bool place(int from, int to);
  void sort_first_time();
  std::vector<int> trains_in_circle(const std::vector<int>& nodes) const;
  void enqueue(int node);
  void sort_by_time();
  void aim(int use, int other, bool ahead);
  void close_circles(int train, bool ahead);

  std::vector<TrainTask> tasks_;
  std::vector<int> base_;  // first node of each train
  std::vector<int> room_;  // nodes reserved for each train
  std::vector<Node> node_;
  std::vector<int> length_;   // nodes in use per train, 0: taken out
  std::vector<int> head_;     // first user of each cell
  long long total_ = 0;
  long long limit_ = std::numeric_limits<long long>::max();
  std::vector<Change> log_;
  std::vector<RankChange> rank_log_;
  static constexpr int kTieBits = 24;
  std::int64_t next_tie_ = 0;

  std::vector<int> touched_;  // nodes whose time may change
  std::vector<BackEdge> edges_;
  std::vector<int> ahead_;    // scratch of place()
  std::vector<int> back_;
  std::vector<std::int64_t> ranks_;
  std::vector<int> queue_;
  std::vector<int> pending_;
  std::vector<int> marked_;
  std::vector<int> own_uses_;  // per cell: a list of uses of the train that is moved
  std::vector<int> hint_;      // per cell: result of the last look-up
  int unsorted_ = 0;
  std::vector<int> left_out_;

  long long best_total_ = std::numeric_limits<long long>::max();
  std::vector<int> best_length_;
  std::vector<BestNode> best_;
  std::vector<int> changed_;  // nodes changed since the best plan was copied
};

}  // namespace rail_recovery
