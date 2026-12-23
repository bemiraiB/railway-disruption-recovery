// schedule.cpp: implementation of schedule.hpp.
#include "schedule.hpp"

#include <algorithm>
#include <fstream>

long long exit_sum(const std::vector<Plan>& plans) {
  long long sum = 0;
  for (const Plan& plan : plans) sum += plan.back().start;
  return sum;
}

long long score(const Problem& problem, const std::vector<Plan>& plans) {
  long long sum = 0;
  for (std::size_t i = 0; i < plans.size(); ++i) {
    sum += std::max(0, plans[i].back().start - problem.trains[i].due);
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
  // Two trains are never on one track in the same second here, so time order (and step order
  // within a train) respects every hand-over.
  std::stable_sort(order.begin(), order.end(),
                   [](const Ref& a, const Ref& b) { return a.time < b.time; });
  std::vector<int> released(static_cast<std::size_t>(problem.tracks), 0);
  std::vector<int> last_user(static_cast<std::size_t>(problem.tracks), -1);
  for (const Ref& ref : order) {
    Plan& plan = plans[static_cast<std::size_t>(ref.train)];
    const auto& ops = problem.trains[static_cast<std::size_t>(ref.train)].ops;
    Step& step = plan[static_cast<std::size_t>(ref.step)];
    const Operation& op = ops[static_cast<std::size_t>(step.op)];
    int start = op.earliest;
    if (op.track >= 0 && last_user[static_cast<std::size_t>(op.track)] != ref.train) {
      start = std::max(start, released[static_cast<std::size_t>(op.track)]);
    }
    if (ref.step > 0) {
      const Step& before = plan[static_cast<std::size_t>(ref.step) - 1];
      const Operation& last = ops[static_cast<std::size_t>(before.op)];
      start = std::max(start, before.start + last.duration);
    }
    step.start = start;
    if (ref.step > 0) {
      const int track =
          ops[static_cast<std::size_t>(plan[static_cast<std::size_t>(ref.step) - 1].op)].track;
      if (track >= 0) {
        int& free_at = released[static_cast<std::size_t>(track)];
        free_at = std::max(free_at, start + problem.release);
        last_user[static_cast<std::size_t>(track)] = ref.train;
      }
    }
  }
  std::vector<Event> events;
  events.reserve(order.size());
  for (const Ref& ref : order) {
    const Step& step = plans[static_cast<std::size_t>(ref.train)][static_cast<std::size_t>(ref.step)];
    events.push_back({step.start, ref.train, step.op});
  }
  std::stable_sort(events.begin(), events.end(),
                   [](const Event& a, const Event& b) { return a.time < b.time; });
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
