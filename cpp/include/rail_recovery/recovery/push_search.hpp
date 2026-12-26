// The route search of PUSH for trains: the earliest route that runs into at most one train.
//
// PUSH (Sanjay and Li, arXiv 2608.06702) plans one robot with a space-time A* whose states
// remember the one robot that was run into so far: meeting it again is free, meeting a second one is
// not allowed. This is the same search on waiting intervals instead of single time steps, so
// that the rival searches as fast as safe-mix does. Written from the paper; no code copied.
//
// Purpose:
//   Declare the search and the grid of who stands where, which must not hold two trains in one
//   place.
//
// Inputs:
//   The rail graph, optional breakdown walls, a plan without clashes on the grid, one train, the
//   trains it must not run into and the clashes to avoid.
//
// Outputs:
//   A route, the train it runs into and the first clash with it.
//
// Example:
//   PushSearch search(graph, walls, now, horizon);
//   PushRoute route = search.find(train, is_protected, bans, /*limit=*/500);

#pragma once

#include <cstdint>
#include <limits>
#include <unordered_map>
#include <vector>

#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

// Clashes with `train` on `cell` (-1: anywhere) from `first` to `last` are not allowed.
struct PushBan {
  int train = -1;
  int cell = -1;
  int first = 0;
  int last = std::numeric_limits<int>::max();
};

struct PushRoute {
  Path path;            // empty: there is no such route
  int met = -1;         // the train it runs into
  int clash_cell = -1;  // where; -1 for a swap of two cells
  int clash_time = -1;
};

class PushSearch {
 public:
  PushSearch(const RailGraph& graph, const std::vector<int>* walls, int first_time, int horizon);

  void put(int train, const Path& path);
  void take_out(const Path& path);
  // The train on `cell` at `time`, or -1.
  int on(int cell, int time) const {
    const std::vector<int>& line = grid_[static_cast<std::size_t>(cell)];
    const std::size_t t = static_cast<std::size_t>(time - first_time_);
    return time >= first_time_ && t < line.size() ? line[t] : -1;
  }
  // Only routes that arrive before `limit` count.
  PushRoute find(const PricedTrain& train, const std::vector<char>& is_protected,
                 const std::vector<PushBan>& bans, int limit);

 private:
  struct Node {
    int state;  // -1 before the train enters the map
    int time;
    int end;  // first later time at which it cannot stay
    int met;
    int parent;
  };
  // Arrivals of node `from` in `to` from `time` on that are still to be generated.
  struct Pending {
    int from;
    int to;
    int time;
    int last_met;
    int last_end;
  };
  struct Entry {
    int f;
    bool clashes;
    int time;
    int index;  // in nodes_, or ~index in pending_
    bool operator<(const Entry& o) const {  // for a heap with the best entry on top
      if (f != o.f) return f > o.f;
      if (clashes != o.clashes) return clashes;
      if (time != o.time) return time < o.time;
      return index < o.index;
    }
  };

  // Whether a train that has met `met` may run into `other` there; `met` may change.
  bool may_meet(int other, int cell, int time, int& met) const;
  bool may_be_on(int cell, int time, int& met) const;
  bool may_step(int from, int to, int time, int& met) const;
  int end_of_stay(int cell, int time, int met) const;
  int to_go(int state, int time) const;
  void push_node(const Node& node);
  void push_arrivals(Pending arrivals);
  void enqueue(const Entry& entry);
  static std::uint64_t key(int state, int met, int end) {
    std::uint64_t h = 0;
    for (const int v : {state, met, end}) {
      h = (h ^ static_cast<std::uint64_t>(v + 2)) * 0x9E3779B97F4A7C15ULL;
      h ^= h >> 29;
    }
    return h;
  }

  const RailGraph& graph_;
  const std::vector<int>* walls_;
  int first_time_;
  int horizon_;
  std::vector<std::vector<int>> grid_;
  const PricedTrain* train_ = nullptr;
  const std::vector<char>* protected_ = nullptr;
  const std::vector<PushBan>* bans_ = nullptr;
  int limit_ = 0;
  std::vector<Node> nodes_;
  std::vector<Pending> pending_;
  std::vector<Entry> open_;
  std::unordered_map<std::uint64_t, int> earliest_;  // arrival per state, met train and interval
};

}  // namespace rail_recovery
