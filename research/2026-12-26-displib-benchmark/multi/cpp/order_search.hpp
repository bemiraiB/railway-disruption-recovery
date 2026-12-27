// order_search.hpp: the train-order search of SPRINT-Rail for steps that hold several tracks.
//
// Same method, moves and settings as the solver's order_search.hpp (alternative graph, job-insertion
// closure, reroute and group moves, kicks, annealing). Different is only the book-keeping: a step starts
// and ends any number of track uses, a use has its own release times, and the score may count at any step.
#pragma once
#include <cstdint>
#include <limits>
#include <vector>

#include "clock.hpp"
#include "problem.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"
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
  bool self_check = false;     // compare with a full recalculation after every move
};

struct OrderStats {
  long long moves[3] = {0, 0, 0};
  long long accepted[3] = {0, 0, 0};
  long long improved[3] = {0, 0, 0};
  long long kicks = 0;
  long long kicks_improved = 0;
};

class OrderSearch {
 public:
  // `plans` must be free of clashes; `floor` is a lower bound of the score.
  OrderSearch(const Problem& problem, const std::vector<Plan>& plans, long long floor, Random& random);
  void run(const OrderSettings& settings, const Deadline& clock, double until, OrderStats& stats);
  long long best_score() const { return best_score_; }
  std::vector<Plan> best_plans() const;
  std::vector<Event> best_events() const;

 private:
  struct Cell {  // a step of a train: a node of the graph
    int train = 0;
    int op = 0;    // op, time and rank are undone when a move is rejected
    int time = 0;
    int rank = 0;  // position in the topological order
    // Scratch:
    int degree = 0;
    int mark = -1;
    int queued = 0;
  };
  // Hold j of the step at node n has slot n * width + j. A use of a track over several steps is
  // named by the slot of its first step.
  struct Slot {
    int use = -1;      // the use this hold belongs to; its own number: a use starts here
    int end = -1;      // node that ends the use, or kEndless
    int before = -2;   // neighbours on the track
    int behind = -2;
    // Scratch:
    int target = -1;
    int link = -1;
  };
  struct Hop {  // a node of the route search
    int op;
    int start;
    int parent;
    int gaps;  // where its list of uses that the train follows begins in gaps_
    double paid;
    int pushed;
  };
  struct Entry {
    double f;
    int start;
    int op;
    int parent;
    int gaps;
    double paid;
    int pushed;
  };
  struct Undo {
    int* where;
    int old;
  };
  static std::size_t at(int i) { return static_cast<std::size_t>(i); }
  int first(int train) const { return base_[at(train)]; }
  int last(int train) const { return base_[at(train)] + length_[at(train)] - 1; }
  Cell& cell(int node) { return cells_[at(node)]; }
  const Cell& cell(int node) const { return cells_[at(node)]; }
  Slot& slot(int s) { return slots_[at(s)]; }
  const Slot& slot(int s) const { return slots_[at(s)]; }
  const Operation& op_of(int node) const { return problem_.trains[at(cell(node).train)].ops[at(cell(node).op)]; }
  int slot_id(int node, int j) const { return node * width_ + j; }
  int start_of(int use) const { return use / width_; }
  int train_of(int use) const { return cell(use / width_).train; }
  int track(int use) const { return op_of(use / width_).holds[at(use % width_)].track; }
  int free_from(int use, int* by = nullptr) const;  // second from which others may enter
  bool in_route(int node) const { return node - first(cell(node).train) < length_[at(cell(node).train)]; }
  void set(int& where, int value) {
    if (where == value) return;
    log_.push_back({&where, where});
    where = value;
  }
  template <typename Visit> void each_start(int node, Visit visit) const;  // uses that start at the node
  template <typename Visit> void each_end(int node, Visit visit) const;    // uses that end at the node

  int earliest(int node) const;
  long long train_score(int train) const;
  int next_user(int track, int use) const { return use >= 0 ? slot(use).behind : head_[at(track)]; }
  int locate(int track, int time);
  void link_after(int use, int track, int before);
  void unlink(int use);
  void take_out(int train);
  void put_route(int train, int end);
  void need(int from, int to);
  bool settle();
  bool reorder();
  void push_ready(int node);
  void undo(std::size_t mark);
  void sort_by_time();
  void keep_best();
  void check() const;

  bool step(const OrderSettings& settings, double heat, OrderStats& stats);
  bool kick(const OrderSettings& settings, double heat, OrderStats& stats);
  bool pick(int cap, int& before, int& after, std::vector<int>& chain);
  bool move_order(int before, int after);
  void force(int use, int other, bool ahead);
  void aim(int use, int other, bool ahead);
  bool insert(int train, int push);

  static constexpr int kEndless = -3;
  const Problem& problem_;
  Random& random_;
  long long floor_;
  int width_ = 1;
  std::vector<int> base_, room_, length_, node_at_, head_;
  std::vector<Cell> cells_;
  std::vector<Slot> slots_;
  std::vector<long long> solo_score_, excess_;
  long long score_ = 0;
  long long give_up_ = std::numeric_limits<long long>::max();
  int alone_ = -1;       // a costly train that waits for nobody
  bool broken_ = false;  // somebody was put behind a train that never leaves
  std::vector<Undo> log_;
  std::vector<int> touched_, window_, queue_, marked_, pending_, focus_, chain_, group_, hint_, taken_;
  int low_ = 0;
  int high_ = -1;
  std::vector<std::vector<int>> seen_;
  std::vector<int> gaps_;
  std::vector<Hop> hops_;
  std::vector<Entry> heap_;
  long long best_score_ = 0;
  std::vector<int> best_length_;
  std::vector<Cell> best_;
};
