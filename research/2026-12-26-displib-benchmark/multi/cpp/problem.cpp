// problem.cpp: read a converted case and precompute lower bounds.
#include "problem.hpp"

#include <fstream>
#include <limits>
#include <set>
#include <stdexcept>

Problem load_problem(const std::string& file) {
  std::ifstream in(file);
  if (!in) throw std::runtime_error("cannot open " + file);
  Problem problem;
  std::size_t trains = 0;
  in >> trains >> problem.tracks;
  problem.trains.resize(trains);
  std::vector<std::set<int>> near(static_cast<std::size_t>(problem.tracks));
  for (Train& train : problem.trains) {
    std::size_t count = 0;
    in >> count;
    train.ops.resize(count);
    for (std::size_t i = 0; i < count; ++i) {
      Operation& op = train.ops[i];
      std::size_t holds = 0;
      std::size_t successors = 0;
      in >> op.earliest >> op.duration >> op.coeff >> op.threshold >> op.increment >> holds;
      op.holds.resize(holds);
      for (Hold& hold : op.holds) in >> hold.track >> hold.release;
      in >> successors;
      op.next.resize(successors);
      for (int& next : op.next) in >> next;
      if (i + 1 < count && (op.coeff > 0 || op.increment > 0)) train.scored_on_the_way = true;
    }
    if (train.ops.back().increment > 0) train.scored_on_the_way = true;
    if (!in) throw std::runtime_error("bad case file " + file);
    // Earliest start of each operation when the train is alone.
    std::vector<int> soonest(count, std::numeric_limits<int>::max() / 4);
    soonest[0] = train.ops[0].earliest;
    for (std::size_t i = 0; i < count; ++i) {
      for (const int n : train.ops[i].next) {
        int& there = soonest[static_cast<std::size_t>(n)];
        there = std::min(there, std::max(soonest[i] + train.ops[i].duration,
                                         train.ops[static_cast<std::size_t>(n)].earliest));
      }
    }
    train.ops.back().exit_floor = train.ops.back().earliest;
    for (std::size_t i = count - 1; i-- > 0;) {
      Operation& op = train.ops[i];
      op.to_go = op.exit_floor = std::numeric_limits<int>::max() / 4;
      op.least_later = std::numeric_limits<long long>::max() / 4;
      for (const int n : op.next) {
        const std::size_t k = static_cast<std::size_t>(n);
        const Operation& next = train.ops[k];
        op.to_go = std::min(op.to_go, op.duration + next.to_go);
        op.exit_floor = std::min(op.exit_floor, std::max(next.exit_floor, next.earliest + next.to_go));
        op.least_later = std::min(op.least_later, step_cost(train, n, soonest[k]) + next.least_later);
        for (const Hold& a : op.holds) {
          for (const Hold& b : next.holds) {
            if (a.track == b.track) continue;
            near[static_cast<std::size_t>(a.track)].insert(b.track);
            near[static_cast<std::size_t>(b.track)].insert(a.track);
          }
        }
      }
    }
  }
  for (const auto& set : near) problem.track_neighbours.emplace_back(set.begin(), set.end());
  return problem;
}
