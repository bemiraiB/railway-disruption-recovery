// LnsSession: construction, single-train planning, delays and the LNS loop.
//
// Purpose:
//   Implement the core of the step-wise search: validate the trains, compute
//   free-flow arrivals, build the initial plan, and run bounded LNS segments
//   that keep a new group plan only when total delay does not grow.
//
// Inputs:
//   See lns_session.hpp: graph, agents, time, horizon, seed, then
//   SegmentRequests.
//
// Outputs:
//   SegmentResults and the session's plans, delays and clock.
//
// Example:
//   LnsSession session(graph, agents, 0, 200, 7);
//   session.initialize(InitialSolution::kPrioritizedPlanning, 2000000);
//   SegmentRequest request;
//   request.max_iterations = 50;
//   session.run(request);

#include <algorithm>
#include <chrono>
#include <stdexcept>
#include <string>
#include <utility>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/space_time_astar.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

double seconds_since(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}

}  // namespace

LnsSession::LnsSession(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
                       int current_time, int horizon, std::uint64_t seed)
    : graph_(std::move(graph)),
      agents_(std::move(agents)),
      current_time_(current_time),
      horizon_(horizon),
      reservations_(graph_ ? graph_->num_cells() : 0),
      random_(seed) {
  if (!graph_) throw std::invalid_argument("LnsSession: graph must not be null");
  const int num_agents = static_cast<int>(agents_.size());
  free_flow_.assign(num_agents, -1);
  paths_.assign(num_agents, Path{});
  auto table = std::make_shared<DistanceTable>();
  for (int i = 0; i < num_agents; ++i) {
    const AgentSpec& agent = agents_[i];
    if (agent.status == AgentStatus::kDone) continue;
    if (agent.target_cell < 0 || agent.target_cell >= graph_->num_cells()) {
      throw std::invalid_argument("LnsSession: agent " + std::to_string(agent.id) +
                                  " has a target outside the grid");
    }
    const int state = start_state(i);
    if (state < 0 || state >= graph_->num_states()) {
      throw std::invalid_argument("LnsSession: agent " + std::to_string(agent.id) +
                                  " has an invalid start state");
    }
    auto it = table->find(agent.target_cell);
    if (it == table->end()) {
      it = table->emplace(agent.target_cell, graph_->distances_to(agent.target_cell)).first;
    }
    const int h = it->second[state];
    if (h == kUnreachable) {
      throw std::invalid_argument("LnsSession: agent " + std::to_string(agent.id) +
                                  " cannot reach its target");
    }
    if (agent.status == AgentStatus::kOnMap) {
      free_flow_[i] = std::max(agent.earliest_move_time - 1, current_time_) + h;
    } else {
      free_flow_[i] = std::max(agent.earliest_move_time, current_time_ + 1) + h;
    }
    active_.push_back(i);
  }
  distances_ = std::move(table);
}

const std::vector<int>& LnsSession::distances(int target_cell) const {
  return distances_->at(target_cell);
}

int LnsSession::start_state(int agent) const {
  const AgentSpec& spec = agents_[agent];
  return spec.status == AgentStatus::kOnMap ? spec.current_state : spec.entry_state;
}

std::optional<Path> LnsSession::plan_single(int agent) {
  const AgentSpec& spec = agents_[agent];
  SearchRequest request;
  request.agent = agent;
  request.off_map = spec.status == AgentStatus::kOffMap;
  request.start_state = start_state(agent);
  request.start_time = current_time_;
  request.earliest_move_time = spec.earliest_move_time;
  request.target_cell = spec.target_cell;
  request.horizon = horizon_;
  request.distances = &distances(spec.target_cell);
  request.max_expansions = max_expansions_;
  return find_path(*graph_, reservations_, request);
}

long long LnsSession::delay_of(int agent) const {
  return static_cast<long long>(paths_[agent].arrival_time()) - free_flow_[agent];
}

long long LnsSession::total_delay() const {
  long long delay = 0;
  for (const int i : active_) delay += delay_of(i);
  return delay;
}

std::vector<long long> LnsSession::train_delays() const {
  std::vector<long long> delays(agents_.size(), 0);
  if (!initialized_) return delays;
  for (const int i : active_) delays[i] = delay_of(i);
  return delays;
}

void LnsSession::initialize(InitialSolution initial, int max_expansions_per_search) {
  if (initialized_) throw std::logic_error("LnsSession: initialize() called twice");
  const Clock::time_point start = Clock::now();
  max_expansions_ = max_expansions_per_search;

  std::string error;
  bool built = false;
  if (initial == InitialSolution::kDelayPropagation) {
    built = build_delay_propagation(&error);
  } else {
    built = build_prioritized();
    if (!built) error = "prioritized planning found no plan";
  }
  if (!built) throw std::runtime_error(error);

  sum_of_costs_ = 0;
  int makespan = current_time_;
  for (const int i : active_) {
    sum_of_costs_ += paths_[i].arrival_time();
    makespan = std::max(makespan, paths_[i].arrival_time());
  }
  horizon_ = std::max(horizon_, makespan + (makespan - current_time_));
  initialized_ = true;
  initial_delay_ = total_delay();
  initial_seconds_ = seconds_since(start);
}

SegmentResult LnsSession::run(const SegmentRequest& request) {
  if (!initialized_) throw std::logic_error("LnsSession: run() before initialize()");
  if (request.group_size < 1) {
    throw std::invalid_argument("SegmentRequest: group_size must be >= 1");
  }
  const Clock::time_point start = Clock::now();
  SegmentResult result;
  long long delay = total_delay();
  result.delay_before = delay;

  const int group_size = std::min<int>(request.group_size, static_cast<int>(active_.size()));
  std::vector<Path> saved;
  while (group_size > 0) {
    if (request.stop_at_zero_delay && delay == 0) break;
    if (request.max_iterations >= 0 && result.iterations >= request.max_iterations) break;
    if (seconds_since(start) >= request.max_seconds) break;
    ++result.iterations;
    ++iterations_;

    std::vector<int> group = select_neighbourhood(group_size, request.neighbourhood);
    order_group(group, request.order);

    long long old_cost = 0;
    saved.clear();
    for (const int i : group) {
      old_cost += paths_[i].arrival_time();
      saved.push_back(paths_[i]);
      reservations_.remove_path(i, paths_[i]);
      paths_[i] = Path{};
    }

    bool ok = true;
    long long new_cost = 0;
    for (const int i : group) {
      std::optional<Path> path = plan_single(i);
      if (!path) {
        ok = false;
        break;
      }
      paths_[i] = std::move(*path);
      reservations_.add_path(i, paths_[i]);
      new_cost += paths_[i].arrival_time();
    }

    if (ok && new_cost <= old_cost) {
      ++result.accepted;
      sum_of_costs_ += new_cost - old_cost;
      if (new_cost < old_cost) {
        delay = total_delay();
        const double now = initial_seconds_ + segment_seconds_ + seconds_since(start);
        result.improvements.push_back({now, iterations_, delay, sum_of_costs_});
      }
    } else {
      if (!ok) ++result.failed;
      // Remove every new path before restoring any old one.
      for (const int i : group) {
        if (!paths_[i].empty()) reservations_.remove_path(i, paths_[i]);
      }
      for (std::size_t g = 0; g < group.size(); ++g) {
        const int i = group[g];
        paths_[i] = std::move(saved[g]);
        reservations_.add_path(i, paths_[i]);
      }
    }
  }

  result.delay_after = delay;
  result.seconds = seconds_since(start);
  segment_seconds_ += result.seconds;
  return result;
}

}  // namespace rail_recovery
