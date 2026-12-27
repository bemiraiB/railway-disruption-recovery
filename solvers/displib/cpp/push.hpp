// push.hpp: the recursive pushing of PUSH (Sanjay and Li, arXiv 2608.06702), adapted to one repair
// of a train timetable. A rival of safe-mix.
//
// PUSH plans robots that keep getting new goals: windows of W steps, a few robots per time step,
// goals per step as the score. Here every train has one exit and the score is lateness, so the
// windows, the staggering and the tasks are gone. What stays is the part that repairs plans:
//
//   PushPlan: a train gets the earliest route that runs into at most ONE train that is not
//   protected. That train is planned again by the same rule, with everybody up the chain protected.
//   When it finds no route it keeps its old one, and the train before looks for another route
//   that avoids this clash. So a failed push is taken back as a whole.
//   Anytime loop: call PushPlan for a random train, keep the new plans when the trains are not later
//   in total.
//
// The plan is valid between two calls, because the old plan is always the fallback. Written
// from the paper; no code was published with it that we found.
#pragma once
#include <cstdint>
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"

struct PushSettings {
  int visits = 10;          // M of the paper: how often one train may be planned in one call
  bool ban_train = false;   // after a failed push avoid the train altogether, not only this clash
  bool draw_late = true;    // draw trains by lateness, not all alike
  bool bounded = true;      // give up a chain once the trains must be later in total
  bool first_pass = true;   // plan every late train once by priority before the anytime loop
};

struct PushStats {
  long long calls = 0;
  long long better = 0;
  long long searches = 0;
  long long pushes = 0;
  long long failed_pushes = 0;
};

// The earliest route that runs into at most one train.
class PushSearch {
 public:
  struct Ban {
    int train;
    int track;  // -1: the whole train
    int from;   // start of the use that must be avoided
  };
  struct Found {
    Plan plan;       // empty: no route
    int met = -1;    // the train it runs into
    Ban clash{};     // the first clash with it
  };
  PushSearch(const Problem& problem, const Occupancy& occupancy)
      : problem_(problem), occupancy_(occupancy) {}
  // Only routes that exit before `limit` count.
  Found find(int train, const std::vector<char>& is_protected, const std::vector<Ban>& bans, long long limit,
             std::uint64_t tie_seed);

 private:
  struct Node {
    int op;
    int start;
    int parent;
    int met;
  };
  struct Entry {
    int f;
    int from;
    int op;
    int start;
    int met;
    std::uint32_t tie;
  };
  struct Later {
    bool operator()(const Entry& a, const Entry& b) const {
      if (a.f != b.f) return a.f > b.f;
      if ((a.met >= 0) != (b.met >= 0)) return a.met >= 0;
      if (a.op != b.op) return a.op < b.op;
      return a.tie > b.tie;
    }
  };
  // Whether the track can be used in [from, to] by a train that has met `met`, which may change.
  bool passes(int track, int from, int to, int& met) const;
  void offer(int from, int op, int start);
  bool dominated(int op, int start, int met) const;

  const Problem& problem_;
  const Occupancy& occupancy_;
  const Train* train_ = nullptr;
  const std::vector<char>* protected_ = nullptr;
  const std::vector<Ban>* bans_ = nullptr;
  std::uint64_t seed_ = 0;
  std::vector<Node> nodes_;
  std::vector<Entry> queue_;
  std::vector<std::vector<int>> labels_;
};

class PushRepair {
 public:
  // `plans` must be valid; it is changed in place and stays valid between calls.
  PushRepair(const Problem& problem, std::vector<Plan>& plans, Random& random,
             const PushSettings& settings);
  void run(const Deadline& clock, double until, double call_seconds, PushStats& stats);

 private:
  void call(int train, const Deadline& clock, double until, PushStats& stats);
  // `slack`: by how much the trains may still get later in total; lowered or raised by the chain.
  bool push_plan(int train, long long& slack, const Deadline& clock, double until, PushStats& stats);
  void put(int train, Plan plan);
  void take_out(int train);
  long long lateness(std::size_t i) const {  // weighted
    const Train& train = problem_.trains[i];
    return exit_cost(train, counted_exit(train, plans_[i]) - train.solo_exit);
  }
  int draw();

  const Problem& problem_;
  std::vector<Plan>& plans_;
  Random& random_;
  PushSettings settings_;
  Occupancy occupancy_;
  PushSearch search_;
  std::vector<char> protected_;
  std::vector<int> visits_;
  std::vector<int> visited_;
  std::vector<std::pair<int, Plan>> undo_;
};
