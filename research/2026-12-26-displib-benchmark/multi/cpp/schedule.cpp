// schedule.cpp: implementation of schedule.hpp.
#include "schedule.hpp"

#include <algorithm>
#include <fstream>

namespace {
std::size_t at(int i) { return static_cast<std::size_t>(i); }
}  // namespace

long long score(const Problem& problem, const std::vector<Plan>& plans) {
  long long sum = 0;
  for (std::size_t i = 0; i < plans.size(); ++i) {
    for (const Step& step : plans[i]) sum += problem.trains[i].ops[at(step.op)].score(step.start);
  }
  return sum;
}

std::vector<Event> tighten(const Problem& problem, std::vector<Plan>& plans) {
  struct Ref {
    int time;
    int train;
    int step;
  };
  std::vector<Ref> order;
  for (std::size_t i = 0; i < plans.size(); ++i) {
    for (std::size_t k = 0; k < plans[i].size(); ++k) {
      order.push_back({plans[i][k].start, static_cast<int>(i), static_cast<int>(k)});
    }
  }
  std::stable_sort(order.begin(), order.end(), [](const Ref& a, const Ref& b) { return a.time < b.time; });
  // Per track: when it is free for others than its last user.
  std::vector<int> free_from(at(problem.tracks), 0);
  std::vector<int> last_user(at(problem.tracks), -1);
  for (const Ref& ref : order) {
    Plan& plan = plans[at(ref.train)];
    const auto& ops = problem.trains[at(ref.train)].ops;
    const Operation& op = ops[at(plan[at(ref.step)].op)];
    int start = op.earliest;
    for (const Hold& hold : op.holds) {
      if (last_user[at(hold.track)] != ref.train) start = std::max(start, free_from[at(hold.track)]);
    }
    if (ref.step > 0) {
      const Step& before = plan[at(ref.step - 1)];
      const Operation& last = ops[at(before.op)];
      start = std::max(start, before.start + last.duration);
      for (const Hold& hold : last.holds) {
        int& free_at = free_from[at(hold.track)];
        free_at = std::max(free_at, start + hold.release);
        last_user[at(hold.track)] = ref.train;
      }
    }
    plan[at(ref.step)].start = start;
  }
  std::vector<Event> events;
  events.reserve(order.size());
  for (const Ref& ref : order) {
    const Step& step = plans[at(ref.train)][at(ref.step)];
    events.push_back({step.start, ref.train, step.op});
  }
  std::stable_sort(events.begin(), events.end(), [](const Event& a, const Event& b) { return a.time < b.time; });
  return events;
}

void write_events(const std::string& file, long long score, const std::vector<Event>& events) {
  std::ofstream out(file);
  out << "{\"objective_value\": " << score << ", \"events\": [";
  for (std::size_t i = 0; i < events.size(); ++i) {
    out << (i ? ",\n" : "\n") << "{\"time\": " << events[i].time << ", \"train\": "
        << events[i].train << ", \"operation\": " << events[i].op << "}";
  }
  out << "]}\n";
}
