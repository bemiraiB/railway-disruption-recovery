// order_search.hpp: improves a finished timetable by changing who goes first.
//
// The timetable is a graph (the alternative graph of Mascis and Pacciarelli, 2002):
// one node per step of a train, an arc from each step to the next, and for every
// track an arc from each user to the following one. The longest path to a node is
// its start time, so changing an order gives exact new times for all trains.
//
// Three moves, all aimed at a hand-over that delays a late train:
//  * order:   one of its two trains is moved past the other. Every further order that
//             this forces is found first (job-insertion closure; Groeflin and Klinkert,
//             2007; Buergy, 2017), so the result has no deadlock.
//  * reroute: the train is taken out and gets the best route through the gaps. It may
//             push later trains back by a limited time.
//  * group:   both trains (and others on the delay chain) are taken out and put back
//             with the waiting train first.
// Moves are accepted by simulated annealing; the best timetable is kept. Only the
// part of the graph that a move touches is recalculated, and a rejected move is
// undone from a log.
#pragma once
#include <cstdint>
#include <limits>
#include <vector>

#include "clock.hpp"
#include "problem.hpp"
#include "schedule.hpp"

struct OrderSettings {
  double hot = 30.0;           // annealing temperature in seconds of delay, at the start ...
  double cold = 1.0;           // ... and at the end
  double order_share = 0.2;    // share of order moves
  double reroute_share = 0.4;  // share of reroute moves; the rest are group moves
  int group = 3;               // most trains in a group move
  int push = 2500;             // most seconds a rerouted train may push another one
  double kick_share = 0.5;     // share of expensive order moves that are repaired by ...
  int kick_steps = 100;        // ... this many further moves before they are judged
  int kick_cost = 60000;       // most seconds such a move may cost before the repair
  int cap = 600;               // a late train is chosen by its delay, at most this many seconds
  int margin = 600;            // a move is dropped early this many seconds above its limit
  bool lazy = true;            // do not redo all times between taking out and putting back
  bool self_check = false;     // compare with a full recalculation after every move
};

struct OrderStats {
  long long moves[3] = {0, 0, 0};
  long long accepted[3] = {0, 0, 0};
  long long improved[3] = {0, 0, 0};
  long long kicks = 0;
  long long kicks_improved = 0;
  long long blocked = 0;  // moves dropped without a full valid timetable
};

class OrderSearch {
 public:
  // `plans` must be free of clashes.
  OrderSearch(const Problem& problem, const std::vector<Plan>& plans, Random& random);

  void run(const OrderSettings& settings, const Deadline& clock, double until, OrderStats& stats);

  long long best_score() const { return best_score_; }
  std::vector<Plan> best_plans() const;
  std::vector<Event> best_events() const;

 private:
  struct Hop {  // a node of the route search
    int op;
    int after;  // the use on the track that the train follows, -1: none
    int start;
    int parent;
    double paid;  // seconds that other trains are pushed back
    int pushed;   // the use that was pushed back last, or -1
  };
  struct Entry {
    double f;
    int start;
    int op;
    int after;
    int parent;
    double paid;
    int pushed;  // the use that was pushed back last, or -1
  };
  struct Undo {
    int* where;
    int old;
  };
  // A node with everything that recalculating its time needs, on one cache line.
  struct alignas(64) Cell {
    int train = 0;
    // Undone when a move is rejected:
    int op = 0;
    int time = 0;
    int rank = 0;       // position in the topological order
    int duration = 0;   // of the operation
    int floor = 0;      // earliest start of the operation
    int track = -1;
    int use_of = -1;    // first node of the use that contains this step, or -1
    int end = -1;       // for the first node of a use: the node that ends it
    int before = -2;    // for the first node of a use: its neighbours on the track
    int behind = -2;
    // Scratch:
    int degree = 0;
    int mark = -1;      // closure search: the step of the moved train it was reached for
    int target = -1;    // closure search: new neighbour of a use of the moved train
    int queued = 0;
  };
  struct BestStep {
    int op;
    int time;
    int rank;
  };
  int first(int train) const { return base_[at(train)]; }
  int last(int train) const { return base_[at(train)] + length_[at(train)] - 1; }
  static std::size_t at(int i) { return static_cast<std::size_t>(i); }
  const Operation& op_of(int node) const {
    return problem_.trains[at(cell(at(node)).train)].ops[at(cell(at(node)).op)];
  }
  Cell& cell(std::size_t node) { return cells_[node]; }
  const Cell& cell(std::size_t node) const { return cells_[node]; }
  void set(int& where, int value) {
    if (where == value) return;
    log_.push_back({&where, where});
    where = value;
  }
  // The node that a logged number belongs to, or -1.
  int node_of(const int* where) const {
    const auto offset = reinterpret_cast<std::uintptr_t>(where) -
                        reinterpret_cast<std::uintptr_t>(cells_.data());
    const std::size_t node = offset / sizeof(Cell);
    return node < cells_.size() ? static_cast<int>(node) : -1;
  }
  void set_operation(int node, int op);

  // Graph
  int track(int use) const { return cell(at(use)).track; }
  int ending(int node) const;  // the use that ends at this node, or -1
  int earliest(int node) const;
  bool in_route(int node) const {
    const int train = cell(at(node)).train;
    return node - first(train) < length_[at(train)];
  }
  long long late(int train) const;
  void link_after(int use, int track, int before);
  int next_user(int track, int use) const {  // after `use`, or the first one for -1
    return use >= 0 ? cell(at(use)).behind : head_[at(track)];
  }
  int locate(int track, int time, int& hint);
  void unlink(int use);
  void take_out(int train);
  void put_route(int train, const std::vector<Hop>& hops, int end);
  void touch(int node);
  void need(int from, int to);
  bool settle();  // new topological order and times; false: deadlock, late first step or too expensive
  bool reorder();
  void push_ready(int node);
  void undo(std::size_t mark);  // back to when the log had this length
  void sort_by_time();
  void keep_best();
  void check() const;

  // Moves
  bool step(const OrderSettings& settings, double heat, OrderStats& stats);
  bool kick(const OrderSettings& settings, double heat, OrderStats& stats);
  bool pick(int cap, int& before, int& after, std::vector<int>& chain);
  bool move_order(int before, int after);
  void force(int use, int other, bool ahead);
  void aim(int use, int other, bool ahead);
  bool insert(int train, int push);

  const Problem& problem_;
  Random& random_;
  int release_ = 0;
  double typical_ = 1.0;     // mean weight: turns the settings in seconds into costs
  std::vector<int> base_;    // first node of each train
  std::vector<int> room_;    // nodes reserved for each train
  std::vector<Cell> cells_;  // the nodes
  // Undone when a move is rejected:
  std::vector<int> length_;  // steps in the route of each train, 0: taken out
  std::vector<int> node_at_; // the node at each position of the topological order
  std::vector<int> head_;    // first use of each track
  long long score_ = 0;
  long long give_up_ = std::numeric_limits<long long>::max();
  std::vector<Undo> log_;

  std::vector<int> touched_;
  int low_ = 0;
  int high_ = -1;
  std::vector<int> window_;
  std::vector<int> queue_;
  std::vector<int> marked_;
  std::vector<int> pending_;
  std::vector<int> focus_;   // trains to choose from, empty: all
  std::vector<int> chain_;
  std::vector<int> group_;
  std::vector<std::vector<int>> hint_;  // the last look-up of each operation
  std::vector<int> taken_;   // last use of the inserted train on each track
  std::vector<std::vector<int>> seen_;  // route search: gaps already reached, per operation
  std::vector<Hop> hops_;
  std::vector<Entry> heap_;

  long long best_score_ = 0;
  std::vector<int> best_length_;
  std::vector<BestStep> best_;
  std::vector<int> changed_;  // nodes changed since the best was copied
  bool copy_all_ = true;
};
