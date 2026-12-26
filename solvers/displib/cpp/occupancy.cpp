// occupancy.cpp: implementation of Occupancy (see occupancy.hpp).
#include "occupancy.hpp"

#include <algorithm>
#include <stdexcept>

Occupancy::Occupancy(const Problem& problem, int slot_seconds, double base, bool track_clashes)
    : problem_(problem), slot_(slot_seconds), base_(base), track_clashes_(track_clashes),
      uses_(static_cast<std::size_t>(problem.tracks)),
      longest_(static_cast<std::size_t>(problem.tracks), 0),
      prices_(static_cast<std::size_t>(problem.tracks)) {}

std::size_t Occupancy::first_candidate(int track, int time) const {
  const auto& list = uses_[static_cast<std::size_t>(track)];
  const int from = time - longest_[static_cast<std::size_t>(track)];
  return static_cast<std::size_t>(
      std::lower_bound(list.begin(), list.end(), from,
                       [](const Use& use, int value) { return use.from < value; }) -
      list.begin());
}

// A train may use a track twice, so the start times are part of the key.
std::uint64_t Occupancy::key(int track, const Use& x, const Use& y) {
  const Use& a = x.train < y.train ? x : y;
  const Use& b = x.train < y.train ? y : x;
  // The track is mixed in like the rest: xor alone would make (4, 3) and (6, 1) the same.
  std::uint64_t h = 0;
  for (const int v : {track, a.train, a.from, b.train, b.from}) {
    h = (h ^ static_cast<std::uint64_t>(v + 1)) * 0x9E3779B97F4A7C15ULL;
    h ^= h >> 29;
  }
  return h;
}

void Occupancy::add_clash(int track, const Use& x, const Use& y) {
  const std::uint64_t k = key(track, x, y);
  if (!position_.emplace(k, clashes_.size()).second) return;  // zero-length twins
  clashes_.push_back({track, std::max(x.from, y.from), std::min(x.to, y.to), x.train, y.train});
  clash_keys_.push_back(k);
}

void Occupancy::drop_clash(int track, const Use& x, const Use& y) {
  const auto it = position_.find(key(track, x, y));
  if (it == position_.end()) return;
  const std::size_t index = it->second;
  position_.erase(it);
  if (index + 1 != clashes_.size()) {
    clashes_[index] = clashes_.back();
    clash_keys_[index] = clash_keys_.back();
    position_[clash_keys_[index]] = index;
  }
  clashes_.pop_back();
  clash_keys_.pop_back();
}

void Occupancy::insert(int train, const Plan& plan) {
  const auto& ops = problem_.trains[static_cast<std::size_t>(train)].ops;
  for (std::size_t k = 0; k + 1 < plan.size(); ++k) {
    const int track = ops[static_cast<std::size_t>(plan[k].op)].track;
    if (track < 0) continue;
    const Use use{plan[k].start, plan[k + 1].start + problem_.closed_after(), train};
    auto& list = uses_[static_cast<std::size_t>(track)];
    if (track_clashes_) {
      for (std::size_t i = first_candidate(track, use.from);
           i < list.size() && list[i].from <= use.to; ++i) {
        if (list[i].to >= use.from && list[i].train != train) add_clash(track, use, list[i]);
      }
    }
    int& longest = longest_[static_cast<std::size_t>(track)];
    longest = std::max(longest, use.to - use.from);
    list.insert(std::upper_bound(list.begin(), list.end(), use.from,
                                 [](int value, const Use& u) { return value < u.from; }),
                use);
  }
}

void Occupancy::erase(int train, const Plan& plan) {
  const auto& ops = problem_.trains[static_cast<std::size_t>(train)].ops;
  for (std::size_t k = 0; k + 1 < plan.size(); ++k) {
    const int track = ops[static_cast<std::size_t>(plan[k].op)].track;
    if (track < 0) continue;
    const Use use{plan[k].start, plan[k + 1].start + problem_.closed_after(), train};
    auto& list = uses_[static_cast<std::size_t>(track)];
    std::size_t i = static_cast<std::size_t>(
        std::lower_bound(list.begin(), list.end(), use.from,
                         [](const Use& u, int value) { return u.from < value; }) -
        list.begin());
    while (i < list.size() && !(list[i].train == train && list[i].to == use.to)) ++i;
    if (i >= list.size() || list[i].from != use.from) {
      throw std::logic_error("Occupancy: erasing a plan that was not inserted");
    }
    list.erase(list.begin() + static_cast<std::ptrdiff_t>(i));
    if (!track_clashes_) continue;
    for (i = first_candidate(track, use.from); i < list.size() && list[i].from <= use.to; ++i) {
      if (list[i].to >= use.from && list[i].train != train) drop_clash(track, use, list[i]);
    }
  }
}

bool Occupancy::is_free(int track, int from, int to) const {
  const auto& list = uses_[static_cast<std::size_t>(track)];
  for (std::size_t i = first_candidate(track, from); i < list.size() && list[i].from <= to; ++i) {
    if (list[i].to >= from) return false;
  }
  return true;
}

int Occupancy::count(int track, int from, int to, bool only_new) const {
  int clashes = 0;
  each_use(track, from, to, [&](const Use& use) {
    if (!only_new || use.from >= from) ++clashes;
    return true;
  });
  return clashes;
}

double Occupancy::charge(int track, int from, int to) const {
  const auto& list = uses_[static_cast<std::size_t>(track)];
  const auto& price = prices_[static_cast<std::size_t>(track)];
  double cost = 0;
  for (std::size_t i = first_candidate(track, from); i < list.size() && list[i].from <= to; ++i) {
    const int a = std::max(from, list[i].from);
    const int b = std::min(to, list[i].to);
    if (a > b) continue;
    cost += base_ * (b - a + 1);
    for (int slot = a / slot_; slot <= b / slot_ && slot < static_cast<int>(price.size()); ++slot) {
      const int seconds = std::min(b, (slot + 1) * slot_ - 1) - std::max(a, slot * slot_) + 1;
      cost += price[static_cast<std::size_t>(slot)] * seconds;
    }
  }
  return cost;
}

int Occupancy::next_release(int track, int time) const {
  const auto& list = uses_[static_cast<std::size_t>(track)];
  int best = -1;
  for (std::size_t i = first_candidate(track, time); i < list.size(); ++i) {
    if (best >= 0 && list[i].from >= best) break;
    if (list[i].to >= time && (best < 0 || list[i].to + 1 < best)) best = list[i].to + 1;
  }
  return best;
}

std::vector<int> Occupancy::users(int track, int from, int to) const {
  const auto& list = uses_[static_cast<std::size_t>(track)];
  std::vector<int> result;
  for (std::size_t i = first_candidate(track, from); i < list.size() && list[i].from <= to; ++i) {
    if (list[i].to >= from) result.push_back(list[i].train);
  }
  std::sort(result.begin(), result.end());
  result.erase(std::unique(result.begin(), result.end()), result.end());
  return result;
}

void Occupancy::raise(int track, int from, int to, double amount) {
  auto& price = prices_[static_cast<std::size_t>(track)];
  const std::size_t last = static_cast<std::size_t>(to / slot_);
  if (last >= price.size()) price.resize(last + 1, 0.0);
  for (std::size_t slot = static_cast<std::size_t>(from / slot_); slot <= last; ++slot) {
    price[slot] = std::min(price[slot] + amount, 1e7);
  }
}

void Occupancy::scale(double factor) {
  base_ = std::min(base_ * factor, 1e7);
  for (auto& line : prices_) {
    for (double& price : line) price = std::min(price * factor, 1e7);
  }
}
