// controller.cpp: a model of how an Indian section controller charts trains by the official rules
// (South Central Railway Operating Manual 2023, p. 61; same text in three other railways' manuals).
//
// Changed for the demo: see chart().
//
// Usage: controller CASE.txt OUT.json TRAINS.txt POLICY key=value ...
//   TRAINS.txt: from classes.py; TRAINS.txt.single: the single-line sections
//   POLICY: weights per class (priority.hpp), used only to choose the best of the charts below
//   order=class|time   highest class first, then by departure; or by departure alone
//   defect=1           a broken-down train gives way to all others
//   limit=1800         a passenger train running to time that waits longer than this for ONE crossing on a
//                      single line moves up one class, and the chart is drawn again (0: off)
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
#include "priority.hpp"
#include "route_search.hpp"
#include "schedule.hpp"

namespace {

struct Kind {
  int rank = 0;
  bool passenger = false;
  bool broken = false;
  bool to_time = true;  // entered within the official 15 minutes
};

std::vector<Plan> chart(const Problem& problem, const std::vector<int>& order) {
  // Demo only: trains already on the line can't be pushed off it. A train that finds no way moves
  // in front of the train charted before it, up to the head of the list, and the chart is drawn again.
  std::vector<int> list = order;
  for (std::size_t redraws = 0; redraws < 40 * order.size(); ++redraws) {
    Occupancy occupancy(problem, 60, 1.0, false);
    RouteSearch search(problem, occupancy);
    std::vector<Plan> plans(problem.trains.size());
    std::size_t k = 0;
    for (; k < list.size(); ++k) {
      const int i = list[k];
      Plan plan = search.find(i, true, 0);
      if (plan.empty()) break;
      occupancy.insert(i, plan);
      plans[static_cast<std::size_t>(i)] = std::move(plan);
    }
    if (k == list.size()) return plans;
    if (k == 0) return {};
    const std::size_t to = redraws < order.size() ? k / 2 : 0;
    std::rotate(list.begin() + static_cast<std::ptrdiff_t>(to), list.begin() + static_cast<std::ptrdiff_t>(k),
                list.begin() + static_cast<std::ptrdiff_t>(k) + 1);
  }
  return {};
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 5) return 2;
  std::map<std::string, std::string> option;
  for (int i = 5; i < argc; ++i) {
    const std::string text = argv[i];
    const auto at = text.find('=');
    option[text.substr(0, at)] = text.substr(at + 1);
  }
  Problem problem = load_problem(argv[1]);
  const std::size_t n = problem.trains.size();
  std::vector<Kind> kinds(n);
  std::ifstream in(argv[3]);
  int rank = 0;
  int broken = 0;
  int late_entry = 0;
  for (Kind& kind : kinds) {
    if (!(in >> rank >> broken >> late_entry)) return 2;
    kind = {rank, rank < 4, broken > 0, late_entry <= 900};
    if (option["order"] == "time") kind.rank = 1;
    if (kind.broken && option["defect"] == "1") kind.rank = 9;
  }
  const Deadline clock;
  const int limit = option.count("limit") ? std::stoi(option["limit"]) : 0;
  apply_priority(PriorityPolicy::load(argv[4]), load_classes(argv[3], n), problem);
  std::vector<char> single(static_cast<std::size_t>(problem.tracks), 0);
  std::ifstream sections(std::string(argv[3]) + ".single");
  if (!sections) return 2;
  for (int track = 0; sections >> track;) single.at(static_cast<std::size_t>(track)) = 1;
  // The longest wait before a single-line section.
  const auto longest_wait = [&](const Train& train, const Plan& plan) {
    int longest = 0;
    for (std::size_t k = 1; k < plan.size(); ++k) {
      const Operation& op = train.ops[static_cast<std::size_t>(plan[k].op)];
      if (op.track < 0 || !single[static_cast<std::size_t>(op.track)]) continue;
      const int ready = std::max(op.earliest, plan[k - 1].start +
                                                  train.ops[static_cast<std::size_t>(plan[k - 1].op)].duration);
      longest = std::max(longest, plan[k].start - ready);
    }
    return longest;
  };
  // Demo only: trains on the line already have entered, so the order of entry comes from a file.
  std::vector<int> entry(n);
  std::ifstream entries(std::string(argv[3]) + ".entry");
  for (int& second : entry) {
    if (!(entries >> second)) return 2;
  }
  const auto departure = [&](int i) { return entry[static_cast<std::size_t>(i)]; };
  std::vector<Plan> best;
  std::vector<Event> events;
  long long least = -1;
  int rounds = 0;
  int waits = 0;  // trains held too long in the first chart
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
    if (rounds == 0 && limit > 0) {
      for (std::size_t i = 0; i < n; ++i) waits += kinds[i].passenger && kinds[i].to_time && !kinds[i].broken && longest_wait(problem.trains[i], plans[i]) > limit;
    }
    for (std::size_t i = 0; i < n; ++i) {
      Kind& kind = kinds[i];
      if (kind.passenger && kind.to_time && !kind.broken && kind.rank > 1 &&
          longest_wait(problem.trains[i], plans[i]) > limit) {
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
  std::printf("{\"score\": %lld, \"seconds\": %.3f, \"rounds\": %d, \"held\": %d}\n", least, clock.seconds(), rounds, waits);
  return 0;
}
