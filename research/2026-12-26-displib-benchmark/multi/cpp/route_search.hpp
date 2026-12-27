// route_search.hpp: the cheapest plan of one train around the others.
//
// A* over (operation, start time) with cost = exit time + prices paid. As in
// interval-based searches (Phillips and Likhachev, 2011; Lam and Stuckey, 2025)
// waiting is not split into seconds: a train starts its next operation at once,
// or when a use of the next track has just ended. In hard mode a clash is
// forbidden, otherwise it costs its price. An operation can hold several tracks at once.
#pragma once
#include <cstdint>
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"

class RouteSearch {
 public:
  RouteSearch(const Problem& problem, const Occupancy& occupancy)
      : problem_(problem), occupancy_(occupancy) {}

  // Returns an empty plan when hard mode finds none, or none that costs less than `limit`.
  Plan find(int train, bool hard, std::uint64_t tie_seed, double limit = 1e18);
  // When above 0, soft mode pays this for every use of a track it runs into, however long the
  // overlap is, instead of the prices per second (the clash count of MAPF-LNS2).
  void price_per_clash(double price) { per_clash_ = price; }
  // A search that runs past `until` on the clock gives up and returns an empty plan.
  void stop_at(const Deadline& clock, double until) {
    clock_ = &clock;
    until_ = until;
  }
  long long expansions() const { return expansions_; }

 private:
  struct Node {
    int op;
    int start;
    int parent;
    double paid;  // prices up to the end of this operation's least duration
  };
  struct Entry {
    double f;
    int from;  // node left
    int op;    // operation entered
    int start;
    bool charged;
    double paid;
    std::uint32_t tie;
  };
  struct Later {
    bool operator()(const Entry& a, const Entry& b) const {
      if (a.f != b.f) return a.f > b.f;
      if (a.op != b.op) return a.op < b.op;
      return a.tie > b.tie;
    }
  };
  // `more`: the train holds the track already and stays on.
  double cost(int track, int from, int to, bool more) const {
    return per_clash_ > 0 ? per_clash_ * occupancy_.count(track, from, to, more)
                          : occupancy_.charge(track, from, to);
  }
  void push(Entry entry);
  void offer(int from, int op, int start);
  bool dominated(int op, int start, double paid) const;
  // Last second an operation started at `start` surely uses its track.
  int least_end(int op, int start, const Hold& hold) const {
    if (op + 1 == static_cast<int>(train_->ops.size())) return kForever;  // the exit keeps its tracks
    return start + train_->ops[static_cast<std::size_t>(op)].duration + hold.closed();
  }
  // Charge for all tracks of `op` over [from, to] plus each track's closing time; -1: not free (hard mode).
  double enter_cost(int op, int start) const;
  double stay_cost(const Operation& op, int from, int to) const;

  const Problem& problem_;
  const Occupancy& occupancy_;
  const Train* train_ = nullptr;
  bool hard_ = false;
  double per_clash_ = 0.0;
  const Deadline* clock_ = nullptr;
  double until_ = 0.0;
  std::uint64_t seed_ = 0;
  std::vector<Node> nodes_;
  std::vector<Entry> queue_;
  std::vector<std::vector<int>> labels_;  // nodes of each operation
  long long expansions_ = 0;
};
