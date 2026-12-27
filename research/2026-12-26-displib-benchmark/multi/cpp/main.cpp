// main.cpp: one run on one case with several tracks per step.
//
// Usage: solve_multi CASE.txt OUT.json seconds=10 seed=0 [group=8 mix_share=0.4 first_mix_share=0.05
//        order=0.3 switch=0.005 window=0.05 check=0]
// SPRINT-Rail: safe first plan, first mixes, repeated safe-mix, LNS, then the train-order search, with the
// same handover rule and the same settings as the solver for one track per step.
#include <algorithm>
#include <cstdio>
#include <exception>
#include <map>
#include <numeric>
#include <set>
#include <string>

#include "first_plan.hpp"
#include "handover.hpp"
#include "lns.hpp"
#include "mix.hpp"
#include "order_search.hpp"
#include "schedule.hpp"

namespace {

// A track that a train holds from the start is free for others only after it, and a track that a train
// keeps at its exit is free for others only before it. Puts the trains in an order that respects this
// where it can, else keeps the given order.
std::vector<int> stands_first(const Problem& problem, const std::vector<int>& order) {
  const auto at = [](int i) { return static_cast<std::size_t>(i); };
  std::vector<std::set<int>> users(at(problem.tracks));
  for (std::size_t i = 0; i < problem.trains.size(); ++i) {
    for (const Operation& op : problem.trains[i].ops) {
      for (const Hold& hold : op.holds) users[at(hold.track)].insert(static_cast<int>(i));
    }
  }
  std::vector<std::set<int>> before(problem.trains.size());
  for (std::size_t i = 0; i < problem.trains.size(); ++i) {
    const int train = static_cast<int>(i);
    for (const Hold& hold : problem.trains[i].ops.front().holds) {
      for (const int other : users[at(hold.track)]) if (other != train) before[at(other)].insert(train);
    }
    for (const Hold& hold : problem.trains[i].ops.back().holds) {
      for (const int other : users[at(hold.track)]) if (other != train) before[i].insert(other);
    }
  }
  std::vector<int> left = order;
  std::vector<int> result;
  while (!left.empty()) {
    auto next = std::find_if(left.begin(), left.end(), [&](int i) { return before[at(i)].empty(); });
    if (next == left.end()) next = left.begin();
    const int train = *next;
    left.erase(next);
    result.push_back(train);
    for (auto& set : before) set.erase(train);
  }
  return result;
}

int run(int argc, char** argv) {
  if (argc < 3) return 2;
  std::map<std::string, std::string> option;
  for (int i = 3; i < argc; ++i) {
    const std::string text = argv[i];
    const auto equals = text.find('=');
    option[text.substr(0, equals)] = text.substr(equals + 1);
  }
  const auto number = [&](const char* name, double fallback) {
    return option.count(name) ? std::stod(option[name]) : fallback;
  };
  Problem problem = load_problem(argv[1]);
  const double seconds = number("seconds", 10);
  Random random(static_cast<std::uint64_t>(number("seed", 0)));
  const Deadline clock;
  const double end = seconds - 0.05 - 0.0002 * static_cast<double>(problem.trains.size());
  long long floor = 0;
  std::vector<Plan> alone(problem.trains.size());
  {
    const Occupancy empty(problem, 60, 1.0, false);
    RouteSearch search(problem, empty);
    for (std::size_t i = 0; i < alone.size(); ++i) {
      alone[i] = search.find(static_cast<int>(i), true, 0);
      problem.trains[i].solo_cost = plan_cost(problem.trains[i], alone[i]);
    }
    floor = score(problem, alone);
  }
  std::vector<int> order(problem.trains.size());
  std::iota(order.begin(), order.end(), 0);
  // Trains that stand on a track come first, then by departure.
  const auto departure = [&](int i) {
    const Train& train = problem.trains[static_cast<std::size_t>(i)];
    if (!train.ops[0].holds.empty()) return -1;
    return train.ops[static_cast<std::size_t>(train.ops[0].next[0])].earliest;
  };
  std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return departure(a) < departure(b); });
  order = stands_first(problem, order);
  // Other orders when this one does not end in a tenth of the time.
  std::vector<Plan> plans(problem.trains.size());
  bool planned = plan_in_order(problem, order, random, clock, 0.1 * end, plans);
  int tries = 1;
  while (!planned && clock.seconds() < end) {
    ++tries;
    std::shuffle(order.begin(), order.end(), random);
    plans.assign(plans.size(), {});
    planned = plan_in_order(problem, order, random, clock, std::min(end, clock.seconds() + 0.1 * end), plans);
  }
  if (!planned) {
    std::printf("{\"error\": \"no valid plan\", \"floor\": %lld, \"tries\": %d}\n", floor, tries);
    return 1;
  }
  const long long first = score(problem, plans);
  const double first_seconds = clock.seconds();
  const double order_from = end * (1.0 - number("order", 0.3));
  const HandoverRule rule{number("switch", 0.005), number("window", 0.05) * end};
  const auto lateness = [&] { return score(problem, plans); };
  MixStats mixed;
  {
    SafeMix mix(problem, plans, random, MixSettings{});
    mix.first_mixes({}, 0, clock, number("first_mix_share", 0.05) * order_from, mixed);
    repair_until_stalled(rule, clock, number("mix_share", 0.4) * end, floor,
                         [&](double until) { mix.run(clock, until, mixed); }, lateness);
  }
  const long long after_mix = score(problem, plans);
  LnsStats lns;
  {
    Lns search(problem, plans, random);
    repair_until_stalled(rule, clock, order_from, floor, [&](double until) {
      search.run(static_cast<int>(number("group", 8)), clock, until, seconds / 100, lns);
    }, lateness);
  }
  const double handed_over = clock.seconds();
  const long long after_repair = score(problem, plans);
  OrderStats moves;
  std::vector<Event> events;
  if (order_from < end) {
    OrderSettings settings;
    settings.self_check = number("check", 0) > 0;
    OrderSearch search(problem, plans, floor, random);
    search.run(settings, clock, end, moves);
    plans = search.best_plans();
    events = search.best_events();
  } else {
    events = tighten(problem, plans);
  }
  const long long final_score = score(problem, plans);
  const double used = clock.seconds();
  write_events(argv[2], final_score, events);
  std::printf("{\"score\": %lld, \"seconds\": %.3f, \"floor\": %lld, \"first\": %lld, \"first_seconds\": %.3f, "
              "\"tries\": %d, \"after_mix\": %lld, \"mix_rounds\": %lld, \"mix_better\": %lld, "
              "\"iterations\": %lld, \"accepted\": %lld, \"after_repair\": %lld, \"handed_over\": %.3f, "
              "\"moves\": [%lld, %lld, %lld], \"moves_accepted\": [%lld, %lld, %lld], \"kicks\": %lld}\n",
              final_score, used, floor, first, first_seconds, tries, after_mix, mixed.rounds, mixed.better,
              lns.iterations, lns.accepted, after_repair, handed_over, moves.moves[0], moves.moves[1],
              moves.moves[2], moves.accepted[0], moves.accepted[1], moves.accepted[2], moves.kicks);
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    return run(argc, argv);
  } catch (const std::exception& error) {
    std::fprintf(stderr, "solve_multi: %s\n", error.what());
    return 1;
  }
}
