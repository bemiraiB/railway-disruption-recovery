// controller.cpp: a model of how an Indian section controller charts trains by published rules.
//
// Usage: controller CASE.txt OUT.json TRAINS.txt key=value ...
//   TRAINS.txt: one line per train: class (1 is the highest) and 1 if it has broken down, else 0
//   order=class|time   highest class first, then by departure; or by departure alone
//   broken=class|first|last   where a broken-down train stands in that order
//   limit=1800   a right-time passenger train held longer than this moves up one class (0: off)
// Trains are drawn on the chart one after another. Each takes the way with the earliest arrival
// that leaves all trains already on the chart alone. The model knows all delays in advance and
// draws without mistakes, which a person can't. Prints one JSON line.
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <map>
#include <numeric>
#include <string>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"
#include "schedule.hpp"

namespace {

struct Kind {
  int rank = 0;
  bool passenger = false;
  bool broken = false;
};

std::vector<Plan> chart(const Problem& problem, const std::vector<int>& order) {
  Occupancy occupancy(problem, 60, 1.0, false);
  RouteSearch search(problem, occupancy);
  std::vector<Plan> plans(problem.trains.size());
  for (const int i : order) {
    Plan plan = search.find(i, true, 0);
    if (plan.empty()) return {};
    occupancy.insert(i, plan);
    plans[static_cast<std::size_t>(i)] = std::move(plan);
  }
  return plans;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 4) return 2;
  std::map<std::string, std::string> option;
  for (int i = 4; i < argc; ++i) {
    const std::string text = argv[i];
    const auto at = text.find('=');
    option[text.substr(0, at)] = text.substr(at + 1);
  }
  const Problem problem = load_problem(argv[1]);
  const std::size_t n = problem.trains.size();
  std::vector<Kind> kinds(n);
  std::ifstream in(argv[3]);
  int rank = 0;
  int broken = 0;
  for (Kind& kind : kinds) {
    if (!(in >> rank >> broken)) return 2;
    kind = {rank, rank < 4, broken > 0};
    if (option["order"] == "time") kind.rank = 1;
    if (kind.broken && option["broken"] == "first") kind.rank = 0;
    if (kind.broken && option["broken"] == "last") kind.rank = 9;
  }
  const Deadline clock;
  const int limit = option.count("limit") ? std::stoi(option["limit"]) : 0;
  std::vector<int> solo(n);
  {
    const Occupancy empty(problem, 60, 1.0, false);
    RouteSearch alone(problem, empty);
    for (std::size_t i = 0; i < n; ++i) solo[i] = alone.find(static_cast<int>(i), true, 0).back().start;
  }
  const auto departure = [&](int i) {
    const Train& train = problem.trains[static_cast<std::size_t>(i)];
    return train.ops[static_cast<std::size_t>(train.ops[0].next[0])].earliest;
  };
  std::vector<Plan> best;
  std::vector<Event> events;
  long long least = -1;
  int rounds = 0;
  for (bool moved = true; moved && rounds < (limit > 0 ? 10 : 1); ++rounds) {
    std::vector<int> order(n);
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) {
      const int x = kinds[static_cast<std::size_t>(a)].rank;
      const int y = kinds[static_cast<std::size_t>(b)].rank;
      return x != y ? x < y : departure(a) < departure(b);
    });
    std::vector<Plan> plans = chart(problem, order);
    if (plans.empty()) break;
    std::vector<Event> now = tighten(problem, plans);
    const long long late = score(problem, plans);
    if (least < 0 || late < least) {
      least = late;
      best = plans;
      events = now;
    }
    moved = false;
    for (std::size_t i = 0; i < n; ++i) {
      Kind& kind = kinds[i];
      if (kind.passenger && !kind.broken && kind.rank > 1 && plans[i].back().start - solo[i] > limit) {
        --kind.rank;
        moved = true;
      }
    }
  }
  if (least < 0) {
    std::puts("{\"error\": \"no valid plan\"}");
    return 1;
  }
  write_events(argv[2], least, events);
  std::printf("{\"score\": %lld, \"seconds\": %.3f, \"rounds\": %d}\n", least, clock.seconds(), rounds);
  return 0;
}
