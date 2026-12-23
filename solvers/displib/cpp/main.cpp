// main.cpp: one run on one case.
//
// Usage: solve CASE.txt OUT.json key=value ...
//   method=arp|lns  seconds=10  seed=0  group=8  first=due|start|random
//   price_share=0.9 restart_share=0.7 base increment unit slot stagnation timetable=1
// Prints one JSON line with the score and what the run did. The clock starts after
// the case has been read and includes everything up to the tightened plan.
#include <algorithm>
#include <cstdio>
#include <map>
#include <numeric>
#include <string>

#include "lns.hpp"
#include "pricing.hpp"
#include "schedule.hpp"

namespace {

double exit_reserve(const Problem& problem) {  // time kept for tightening
  return 0.02 + 0.0001 * static_cast<double>(problem.trains.size());
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 3) return 2;
  std::map<std::string, std::string> option;
  for (int i = 3; i < argc; ++i) {
    const std::string text = argv[i];
    const auto at = text.find('=');
    option[text.substr(0, at)] = text.substr(at + 1);
  }
  const auto number = [&](const char* name, double fallback) {
    return option.count(name) ? std::stod(option[name]) : fallback;
  };
  Problem problem = load_problem(argv[1]);
  const bool arp = option["method"] != "lns";
  const double seconds = number("seconds", 10);
  Random random(static_cast<std::uint64_t>(number("seed", 0)));

  const Deadline clock;
  const double end = seconds - exit_reserve(problem);
  long long floor = 0;
  {
    const Occupancy empty(problem, 60, 1.0, false);
    RouteSearch alone(problem, empty);
    for (std::size_t i = 0; i < problem.trains.size(); ++i) {
      problem.trains[i].solo_exit = alone.find(static_cast<int>(i), true, 0).back().start;
      floor += std::max(0, problem.trains[i].solo_exit - problem.trains[i].due);
    }
  }
  // The safe first plan: trains one by one, the earliest first.
  std::vector<int> order(problem.trains.size());
  std::iota(order.begin(), order.end(), 0);
  const auto departure = [&](int i) {
    const Train& train = problem.trains[static_cast<std::size_t>(i)];
    return train.ops[static_cast<std::size_t>(train.ops[0].next[0])].earliest;
  };
  if (option["first"] == "random") {
    std::shuffle(order.begin(), order.end(), random);
  } else {
    std::stable_sort(order.begin(), order.end(),
                     [&](int a, int b) { return departure(a) < departure(b); });
  }
  std::vector<Plan> plans(problem.trains.size());
  if (!plan_in_order(problem, order, random, clock, end, plans)) {
    std::puts("{\"error\": \"no first plan\"}");
    return 1;
  }
  const long long first = score(problem, plans);
  const double first_seconds = clock.seconds();

  PricingStats pricing;
  int attempts = 0;
  long long priced = -1;
  double priced_seconds = 0;
  if (arp) {
    PricingSettings settings;
    const bool timetable = number("timetable", 1) > 0;
    settings.base = number("base", settings.base);
    settings.increment = number("increment", settings.increment);
    settings.clash_unit = number("unit", settings.clash_unit);
    settings.slot_seconds = static_cast<int>(number("slot", settings.slot_seconds));
    settings.stagnation_rounds = static_cast<int>(number("stagnation", settings.stagnation_rounds));
    // First attempt from the timetable; while time is left, more attempts, every second one
    // from scratch. The best plan goes to the LNS.
    const double last_start = number("restart_share", 0.7) * end;
    const double price_until = number("price_share", 0.9) * end;
    do {
      settings.timetable_start = timetable && attempts % 2 == 0;
      const bool again = attempts > 0;
      PricingStats stats;
      std::vector<Plan> found = run_pricing(problem, settings, clock, again ? last_start : price_until,
                                            again ? last_start : end, random, stats);
      if (!again) {
        pricing = stats;
        priced_seconds = clock.seconds();
        if (!found.empty()) priced = score(problem, found);
      }
      ++attempts;
      if (!found.empty() && exit_sum(found) < exit_sum(plans)) plans = std::move(found);
    } while (clock.seconds() < last_start);
  }
  const long long before_lns = score(problem, plans);
  LnsStats lns;
  Lns search(problem, plans, random);
  search.run(static_cast<int>(number("group", 8)), clock, end, seconds / 100, lns);
  const long long padded = score(problem, plans);
  const std::vector<Event> events = tighten(problem, plans);
  const long long final_score = score(problem, plans);
  const double used = clock.seconds();
  write_events(argv[2], final_score, events);
  std::printf(
      "{\"score\": %lld, \"seconds\": %.3f, \"first\": %lld, \"first_seconds\": %.3f, "
      "\"floor\": %lld, \"priced\": %lld, \"priced_seconds\": %.3f, \"solved\": %d, "
      "\"repaired\": %d, \"rounds\": %lld, \"perturbations\": %d, \"clashes_start\": %zu, "
      "\"clashes_end\": %zu, \"iterations\": %lld, \"accepted\": %lld, \"padded\": %lld, "
      "\"attempts\": %d, \"before_lns\": %lld}\n",
      final_score, used, first, first_seconds, floor, priced, priced_seconds, pricing.solved,
      pricing.repaired, pricing.rounds, pricing.perturbations, pricing.clashes_at_start,
      pricing.clashes_at_end, lns.iterations, lns.accepted, padded, attempts,
      before_lns);
  return 0;
}
