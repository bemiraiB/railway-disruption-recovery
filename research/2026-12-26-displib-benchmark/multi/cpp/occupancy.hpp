// occupancy.hpp: who holds which track when, the clashes, and their prices.
//
// A train that enters a track at second a and leaves it at second b uses the
// closed interval [a, b]. Two uses clash when the intervals share a second. So a
// track is handed over one second after it was left; this rules out trains that
// swap places at the same instant. tighten() in schedule.cpp removes the extra
// second again wherever that is allowed.
//
// The price is adaptive resource pricing on seconds: sharing a second of a track
// costs (base + price of that track and time slot) for each other train there.
#pragma once
#include <cstdint>
#include <unordered_map>
#include <vector>

#include "problem.hpp"

struct Use {
  int from;
  int to;
  int train;
};

struct Clash {
  int track;
  int from;  // shared seconds [from, to]
  int to;
  int a;
  int b;
};

class Occupancy {
 public:
  Occupancy(const Problem& problem, int slot_seconds, double base, bool track_clashes);

  void insert(int train, const Plan& plan);
  void erase(int train, const Plan& plan);

  // Cost of using `track` in seconds [from, to] next to its current users.
  double charge(int track, int from, int to) const;
  bool is_free(int track, int from, int to) const;
  // Number of uses that share a second with [from, to]. With `only_new`, uses that already
  // held the track at from - 1 do not count, because a train that waits on has met them before.
  int count(int track, int from, int to, bool only_new) const;
  // Calls visit(use) for every use that shares a second with [from, to] until it returns false.
  template <typename Visit>
  bool each_use(int track, int from, int to, Visit visit) const {
    const auto& list = uses_[static_cast<std::size_t>(track)];
    for (std::size_t i = first_candidate(track, from); i < list.size() && list[i].from <= to; ++i) {
      if (list[i].to >= from && !visit(list[i])) return false;
    }
    return true;
  }
  // First second after `time` at which one of the uses at or after `time` has ended, or -1.
  int next_release(int track, int time) const;
  std::vector<int> users(int track, int from, int to) const;
  const std::vector<Use>& uses(int track) const { return uses_[static_cast<std::size_t>(track)]; }

  const std::vector<Clash>& clashes() const { return clashes_; }
  void raise(int track, int from, int to, double amount);
  void scale(double factor);
  void set_base(double base) { base_ = base; }

 private:
  std::size_t first_candidate(int track, int time) const;
  static std::uint64_t key(int track, const Use& x, const Use& y);
  void add_clash(int track, const Use& x, const Use& y);
  void drop_clash(int track, const Use& x, const Use& y);

  const Problem& problem_;
  int slot_;
  double base_;
  bool track_clashes_;
  std::vector<std::vector<Use>> uses_;  // by start time
  std::vector<int> longest_;            // longest use ever seen on a track
  std::vector<std::vector<double>> prices_;
  std::vector<Clash> clashes_;
  std::vector<std::uint64_t> clash_keys_;
  std::unordered_map<std::uint64_t, std::size_t> position_;
};
