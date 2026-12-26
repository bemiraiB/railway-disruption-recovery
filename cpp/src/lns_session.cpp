// LnsSession: construction, single-train planning, delays and the first plan.
//
// Purpose:
//   Implement the core of the step-wise search: validate the trains, compute
//   free-flow arrivals, single-train planning, delays and the initial plan.
//   The LNS loop itself is in lns_loop.cpp.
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

#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/space_time_astar.hpp"

namespace rail_recovery {
namespace {

using Clock = std::chrono::steady_clock;

double seconds_since(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}

}  // namespace

LnsSession::LnsSession(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
                       int current_time, int horizon, std::uint64_t seed,
                       bool stay_at_target)
    : graph_(std::move(graph)),
      agents_(std::move(agents)),
      current_time_(current_time),
      horizon_(horizon),
      reservations_(graph_ ? graph_->num_cells() : 0, stay_at_target),
      random_(seed) {
  if (!graph_) throw std::invalid_argument("LnsSession: graph must not be null");
  const int num_agents = static_cast<int>(agents_.size());
  free_flow_.assign(num_agents, -1);
  tabu_.assign(num_agents, 0);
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
  if (interval_search_ != nullptr) {
    Path path = interval_search_->find(priced_train(agent, 0));
    if (path.empty()) return std::nullopt;
    return path;
  }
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
  request.random_ties = random_ties_;
  if (random_ties_) request.tie_seed = random_.below(UINT64_MAX);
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

void LnsSession::initialize(InitialSolution initial, int max_expansions_per_search,
                            SearchMode mode, double max_seconds) {
  if (initialized_) throw std::logic_error("LnsSession: initialize() called twice");
  const Clock::time_point start = Clock::now();
  max_expansions_ = max_expansions_per_search;
  random_ties_ = mode == SearchMode::kOriginal;

  std::string error;
  bool built = false;
  if (initial == InitialSolution::kDelayPropagation) {
    built = build_delay_propagation(&error);
  } else if (initial == InitialSolution::kPushAndSwap) {
    built = build_push_and_swap(max_seconds, &error);
  } else {
    built = build_prioritized(mode, max_seconds);
    if (!built) error = "prioritized planning found no plan";
  }
  if (!built) throw std::runtime_error(error);
  finish_initialize(seconds_since(start));
}

void LnsSession::initialize_with_plan(const std::vector<std::vector<int>>& cells,
                                      int max_expansions_per_search, SearchMode mode) {
  if (initialized_) throw std::logic_error("LnsSession: initialize() called twice");
  const Clock::time_point start = Clock::now();
  max_expansions_ = max_expansions_per_search;
  random_ties_ = mode == SearchMode::kOriginal;
  if (cells.size() != agents_.size()) {
    throw std::invalid_argument("initialize_with_plan: one cell sequence per train is needed");
  }
  std::vector<std::vector<int>> plans;
  for (const int i : active_) plans.push_back(cells[i]);
  std::string error;
  if (!adopt_cell_plans(active_, plans, &error)) throw std::invalid_argument(error);
  finish_initialize(seconds_since(start));
}

void LnsSession::finish_initialize(double seconds) {
  finish_first_plan();
  initial_seconds_ = seconds;
}

void LnsSession::finish_first_plan() {
  sum_of_costs_ = 0;
  int makespan = current_time_;
  for (const int i : active_) {
    sum_of_costs_ += paths_[i].arrival_time();
    makespan = std::max(makespan, paths_[i].arrival_time());
  }
  horizon_ = std::max(horizon_, makespan + (makespan - current_time_));
  initialized_ = true;
  initial_delay_ = total_delay();
}

}  // namespace rail_recovery
