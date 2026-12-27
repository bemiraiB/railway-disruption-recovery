// main.cpp: one run on one case.
//
// Usage: solve CASE.txt OUT.json key=value ...
//   method=arp|lns|mix|lns2|push  seconds=10  seed=0  group=8  first=due|start|random
//   lns2_group lns2_share; push_share visits ban_train draw_late bounded first_pass; repeat=push (after the first mixes)
//   order=0.5 (share of the time for the order search, 0: off) hot cold order_moves reroute_moves
//   order_group push cap margin check=1
//   switch=0.005 (hand over to the order search when a window of route repair gains less; order is
//   then its least share) window=0.05 (share of the time)
//   priority=FILE classes=FILE  (weights per train class, see priority.hpp; without them all trains count alike)
//   chart=1 (with a priority: also try the plan that places the trains class by class)
//   starts race kick kick_steps kick_cost lazy
//   price_share=0.9 restart_share=0.7 base increment unit slot stagnation timetable=1
// Prints one JSON line with the score and what the run did. The clock starts after
// the case has been read and includes everything up to the tightened plan.
#include <algorithm>
#include <cstdio>
#include <exception>
#include <map>
#include <memory>
#include <numeric>
#include <string>

#include "collisions.hpp"
#include "handover.hpp"
#include "lns.hpp"
#include "mix.hpp"
#include "order_search.hpp"
#include "pricing.hpp"
#include "priority.hpp"
#include "push.hpp"
#include "schedule.hpp"

namespace {

double exit_reserve(const Problem& problem) {  // time kept for tightening
  return 0.02 + 0.0001 * static_cast<double>(problem.trains.size());
}

int run(int argc, char** argv) {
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
  if (option.count("priority") != option.count("classes")) return 2;
  if (option.count("priority") > 0) {
    apply_priority(PriorityPolicy::load(option["priority"]),
                   load_classes(option["classes"], problem.trains.size()), problem);
  }
  const std::string method = option["method"];
  const bool arp = method != "lns" && method != "mix" && method != "lns2" && method != "push";
  const double seconds = number("seconds", 10);
  Random random(static_cast<std::uint64_t>(number("seed", 0)));

  const Deadline clock;
  const double end = seconds - exit_reserve(problem);
  double order_from = end * (1.0 - number("order", 0.7));
  const HandoverRule rule{number("switch", 0), number("window", 0.05) * end};
  const auto lateness = [&](const std::vector<Plan>& now) { return score(problem, now); };
  long long floor = 0;
  {
    const Occupancy empty(problem, 60, 1.0, false);
    RouteSearch alone(problem, empty);
    for (std::size_t i = 0; i < problem.trains.size(); ++i) {
      problem.trains[i].solo_exit = alone.find(static_cast<int>(i), true, 0).back().start;
      const Train& train = problem.trains[i];
      floor += exit_cost(train, std::max(0, train.solo_exit - train.due));
    }
  }
  // With a running timetable only lateness against it counts.
  const bool follow = option.count("timetable_file") > 0;
  if (follow) {
    for (Train& train : problem.trains) {
      train.counts_from = train.due;
      train.solo_exit = std::max(train.solo_exit, train.due);
    }
  }
  // The safe first plan: trains one by one, the earliest first.
  std::vector<int> order(problem.trains.size());
  std::iota(order.begin(), order.end(), 0);
  const auto departure = [&](int i) {
    const Train& train = problem.trains[static_cast<std::size_t>(i)];
    if (train.ops[0].track >= 0) return -1;  // stands on a track from the start
    return train.ops[static_cast<std::size_t>(train.ops[0].next[0])].earliest;
  };
  if (option["first"] == "random") {
    std::shuffle(order.begin(), order.end(), random);
  } else {
    std::stable_sort(order.begin(), order.end(),
                     [&](int a, int b) { return departure(a) < departure(b); });
  }
  std::vector<Plan> plans(problem.trains.size());
  const double first_end = number("first_share", 0.1) * end;
  // With a running timetable the safe plan is that timetable with the new delays passed on.
  if (follow) plans = follow_timetable(problem, option["timetable_file"]);
  const bool planned = follow || plan_in_order(problem, order, random, clock, first_end, plans);
  if (!planned) plans.clear();
  if (planned && number("chart", 0) > 0) {
    std::vector<int> by_class = order;
    std::stable_sort(by_class.begin(), by_class.end(), [&](int a, int b) {
      return problem.trains[static_cast<std::size_t>(a)].weight > problem.trains[static_cast<std::size_t>(b)].weight;
    });
    std::vector<Plan> chart(problem.trains.size());
    if (plan_in_order(problem, by_class, random, clock, clock.seconds() + first_end, chart) &&
        score(problem, chart) < score(problem, plans)) {
      plans = std::move(chart);
    }
  }
  const long long first = planned ? score(problem, plans) : -1;
  const double first_seconds = clock.seconds();

  std::vector<std::vector<Plan>> others;  // every priced plan, for the race below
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
    const double last_start = number("restart_share", order_from < end ? 0.95 : 0.7) * order_from;
    const double price_until = number("price_share", 0.9) * order_from;
    do {
      settings.timetable_start = timetable && attempts % 2 == 0;
      const bool again = attempts > 0;
      PricingStats stats;
      std::vector<Plan> found = run_pricing(problem, settings, clock, again ? last_start : price_until,
                                            again ? last_start : order_from, random, stats);
      if (!again) {
        pricing = stats;
        priced_seconds = clock.seconds();
        if (!found.empty()) priced = score(problem, found);
      }
      ++attempts;
      if (found.empty()) continue;
      if (plans.empty() || exit_sum(problem, found) < exit_sum(problem, plans)) plans = found;
      others.push_back(std::move(found));
    } while (clock.seconds() < last_start);
  }
  if (plans.empty() && !arp) {  // the rival then starts from one priced plan
    plans = run_pricing(problem, PricingSettings{}, clock, 0.9 * end, end, random, pricing);
  }
  if (plans.empty()) {
    std::puts("{\"error\": \"no valid plan\"}");
    return 1;
  }
  const long long before_lns = score(problem, plans);
  MixStats mixed;
  long long after_first = -1;
  if (option["method"] == "mix") {  // repeated safe-mix, then LNS in the time left
    MixSettings settings;
    settings.lowest_price = number("lowest", settings.lowest_price);
    settings.highest_price = number("highest", settings.highest_price);
    settings.max_pushes = static_cast<int>(number("max_pushes", settings.max_pushes));
    SafeMix mix(problem, plans, random, settings);
    std::vector<Plan> late;
    if (follow) late = late_timetable(problem, option["timetable_file"]);
    mix.first_mixes(late, static_cast<int>(number("late_mixes", 1000000)), clock, number("first_mix_share", 0.2) * order_from, mixed);
    after_first = score(problem, plans);
    if (option["repeat"] != "push") {
      const double stop = number("mix_share", 0.4) * (rule.least_gain > 0 ? end : order_from);
      repair_until_stalled(rule, clock, stop, floor,
                           [&](double until) { mix.run(clock, until, mixed); },
                           [&] { return lateness(plans); });
    }
  }
  CollisionStats collisions;
  if (method == "lns2") {  // MAPF-LNS2 from the late timetable; LNS keeps the safe plan if it fails
    if (!follow) return 2;
    CollisionSearch search(problem, late_timetable(problem, option["timetable_file"]), random);
    if (search.run(static_cast<int>(number("lns2_group", 8)), clock,
                   number("lns2_share", 0.5) * order_from, collisions) &&
        score(problem, search.plans()) < score(problem, plans)) {
      plans = search.plans();
    }
  }
  PushStats pushed;
  if (method == "push" || option["repeat"] == "push") {  // PUSH from the safe plan or the first mixes
    PushSettings settings;
    settings.visits = static_cast<int>(number("visits", settings.visits));
    settings.ban_train = number("ban_train", settings.ban_train) > 0;
    settings.draw_late = number("draw_late", settings.draw_late) > 0;
    settings.bounded = number("bounded", settings.bounded) > 0;
    settings.first_pass = number("first_pass", settings.first_pass) > 0;
    PushRepair repair(problem, plans, random, settings);
    repair.run(clock, number(method == "push" ? "push_share" : "mix_share", method == "push" ? 0.5 : 0.4) * order_from, seconds / 100, pushed);
  }
  const long long after_mix = score(problem, plans);
  LnsStats lns;
  Lns search(problem, plans, random);
  repair_until_stalled(
      rule, clock, order_from, floor,
      [&](double until) {
        search.run(static_cast<int>(number("group", 8)), clock, until, seconds / 100, lns);
      },
      [&] { return lateness(plans); });
  const bool ordering = order_from < end;
  const double handed_over = clock.seconds();
  if (rule.least_gain > 0) order_from = std::min(order_from, handed_over);
  const long long padded = score(problem, plans);
  std::vector<Event> events;
  OrderStats moves;
  if (ordering) {
    OrderSettings settings;
    settings.hot = number("hot", settings.hot);
    settings.cold = number("cold", settings.cold);
    settings.order_share = number("order_moves", settings.order_share);
    settings.reroute_share = number("reroute_moves", settings.reroute_share);
    settings.group = static_cast<int>(number("order_group", settings.group));
    settings.push = static_cast<int>(number("push", settings.push));
    settings.cap = static_cast<int>(number("cap", settings.cap));
    settings.margin = static_cast<int>(number("margin", settings.margin));
    settings.lazy = number("lazy", settings.lazy) > 0;
    settings.kick_share = number("kick", settings.kick_share);
    settings.kick_steps = static_cast<int>(number("kick_steps", settings.kick_steps));
    settings.kick_cost = static_cast<int>(number("kick_cost", settings.kick_cost));
    settings.self_check = number("check", 0) > 0;
    // A race: the best few plans get a short search each, and the winner gets the rest.
    const std::size_t starts = static_cast<std::size_t>(number("starts", 4));
    const double race_end = order_from + number("race", 0.5) * (end - order_from);
    std::sort(others.begin(), others.end(), [&](const auto& a, const auto& b) {
      return score(problem, a) < score(problem, b);
    });
    others.insert(others.begin(), plans);
    if (others.size() > starts) others.resize(starts);
    const double lap = (race_end - order_from) / static_cast<double>(others.size());
    std::unique_ptr<OrderSearch> best;
    for (std::size_t k = 0; k < others.size(); ++k) {
      auto runner = std::make_unique<OrderSearch>(problem, others[k], random);
      if (others.size() > 1) {
        runner->run(settings, clock, order_from + lap * static_cast<double>(k + 1), moves);
      }
      if (!best || runner->best_score() < best->best_score()) best = std::move(runner);
    }
    best->run(settings, clock, end, moves);
    plans = best->best_plans();
    events = best->best_events();
  } else {
    events = tighten(problem, plans);
  }
  const long long final_score = score(problem, plans);
  const double used = clock.seconds();
  write_events(argv[2], final_score, events);
  std::printf(
      "{\"handed_over\": %.3f, \"score\": %lld, \"seconds\": %.3f, \"first\": %lld, \"first_seconds\": %.3f, "
      "\"floor\": %lld, \"priced\": %lld, \"priced_seconds\": %.3f, \"solved\": %d, "
      "\"repaired\": %d, \"rounds\": %lld, \"perturbations\": %d, \"clashes_start\": %zu, "
      "\"clashes_end\": %zu, \"iterations\": %lld, \"accepted\": %lld, \"padded\": %lld, "
      "\"attempts\": %d, \"before_lns\": %lld, \"moves\": [%lld, %lld, %lld], "
      "\"moves_accepted\": [%lld, %lld, %lld], \"moves_improved\": [%lld, %lld, %lld], "
      "\"moves_blocked\": %lld, \"kicks\": %lld, \"kicks_improved\": %lld, "
      "\"mix\": [%lld, %lld, %lld, %lld, %lld, %lld], \"after_mix\": %lld, "
      "\"collisions\": [%d, %d, %lld], \"solved_seconds\": %.3f, "
      "\"push\": [%lld, %lld, %lld, %lld, %lld]}\n",
      handed_over, final_score, used, first, first_seconds, floor, priced, priced_seconds, pricing.solved,
      pricing.repaired, pricing.rounds, pricing.perturbations, pricing.clashes_at_start,
      pricing.clashes_at_end, lns.iterations, lns.accepted, padded, attempts,
      before_lns, moves.moves[0], moves.moves[1], moves.moves[2], moves.accepted[0], moves.accepted[1],
      moves.accepted[2], moves.improved[0], moves.improved[1], moves.improved[2], moves.blocked, moves.kicks, moves.kicks_improved,
      mixed.rounds, mixed.kept, mixed.better, mixed.safe_ways, mixed.first_mixes, after_first, after_mix,
      collisions.pairs_at_start, collisions.pairs_at_end, collisions.rounds, collisions.solved_seconds,
      pushed.calls, pushed.better, pushed.searches, pushed.pushes, pushed.failed_pushes);
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    return run(argc, argv);
  } catch (const std::exception& error) {
    std::fprintf(stderr, "solve: %s\n", error.what());
    return 1;
  }
}
