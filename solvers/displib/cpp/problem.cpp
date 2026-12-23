// problem.cpp: read a converted case and precompute lower bounds.
#include "problem.hpp"

#include <algorithm>
#include <fstream>
#include <limits>
#include <set>
#include <stdexcept>

Problem load_problem(const std::string& file) {
  std::ifstream in(file);
  if (!in) throw std::runtime_error("cannot open " + file);
  Problem problem;
  int trains = 0;
  in >> trains >> problem.tracks >> problem.release;
  problem.trains.resize(static_cast<std::size_t>(trains));
  std::vector<std::set<int>> near(static_cast<std::size_t>(problem.tracks));
  for (Train& train : problem.trains) {
    int count = 0;
    in >> count >> train.due;
    train.ops.resize(static_cast<std::size_t>(count));
    for (Operation& op : train.ops) {
      int successors = 0;
      in >> op.earliest >> op.duration >> op.track >> successors;
      op.next.resize(static_cast<std::size_t>(successors));
      for (int& next : op.next) in >> next;
    }
    if (!in) throw std::runtime_error("bad case file " + file);
    train.ops.back().exit_floor = train.ops.back().earliest;
    for (int i = count - 2; i >= 0; --i) {
      Operation& op = train.ops[static_cast<std::size_t>(i)];
      op.to_go = op.exit_floor = std::numeric_limits<int>::max() / 4;
      for (const int n : op.next) {
        const Operation& next = train.ops[static_cast<std::size_t>(n)];
        op.to_go = std::min(op.to_go, op.duration + next.to_go);
        op.exit_floor =
            std::min(op.exit_floor, std::max(next.exit_floor, next.earliest + next.to_go));
        if (op.track >= 0 && next.track >= 0 && op.track != next.track) {
          near[static_cast<std::size_t>(op.track)].insert(next.track);
          near[static_cast<std::size_t>(next.track)].insert(op.track);
        }
      }
    }
  }
  for (const auto& set : near) problem.track_neighbours.emplace_back(set.begin(), set.end());
  return problem;
}
