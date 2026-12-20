// Step-wise anytime MAPF-LNS search over one replanning problem.
//
// Purpose:
//   Hold the state of one repair search so a caller can build the safe
//   initial plan once and then run LNS in segments, changing the group size
//   and replanning order between segments. Copying a session clones it: the
//   copy continues independently with its own plans, random generator and
//   clock, while the immutable rail graph and distance tables are shared.
//
// Inputs:
//   A rail graph, one AgentSpec per train, the current time step, a search
//   horizon and a random seed; then an InitialSolution choice and a sequence
//   of SegmentRequests.
//
// Outputs:
//   A SegmentResult per run() call, and accessors for the current plans,
//   per-train delays, total delay and the session clock.
//
// Example:
//   LnsSession session(graph, agents, /*current_time=*/12, /*horizon=*/600, /*seed=*/0);
//   session.initialize(InitialSolution::kDelayPropagation, 2000000);
//   SegmentRequest request;
//   request.group_size = 8;
//   request.max_seconds = 0.125;
//   SegmentResult result = session.run(request);
//   LnsSession rollout = session;  // independent clone

#pragma once

#include <cstdint>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/random.hpp"
#include "rail_recovery/reservation_table.hpp"
#include "rail_recovery/types.hpp"

namespace rail_recovery {

class LnsSession {
 public:
  // Throws std::invalid_argument when a train's target or start is invalid or unreachable.
  LnsSession(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
             int current_time, int horizon, std::uint64_t seed);

  // Builds the first feasible plan and starts the session clock. Throws
  // std::runtime_error when no plan is found and std::logic_error when called twice.
  void initialize(InitialSolution initial, int max_expansions_per_search);

  // Runs LNS iterations with one action until a limit is reached. Throws
  // std::logic_error before initialize() and std::invalid_argument for group_size < 1.
  SegmentResult run(const SegmentRequest& request);

  // Replaces the random generator, so a clone can explore a different future.
  void reseed(std::uint64_t seed) { random_ = Random(seed); }

  long long total_delay() const;
  long long initial_delay() const { return initial_delay_; }
  long long sum_of_costs() const { return sum_of_costs_; }
  std::vector<long long> train_delays() const;  // 0 for trains already done
  int num_active() const { return static_cast<int>(active_.size()); }
  int iterations() const { return iterations_; }
  double elapsed_seconds() const { return initial_seconds_ + segment_seconds_; }
  double initial_solution_seconds() const { return initial_seconds_; }
  bool initialized() const { return initialized_; }
  int horizon() const { return horizon_; }
  int current_time() const { return current_time_; }
  const std::vector<Path>& paths() const { return paths_; }
  const std::vector<int>& free_flow() const { return free_flow_; }
  const std::vector<AgentSpec>& agents() const { return agents_; }

 private:
  using DistanceTable = std::unordered_map<int, std::vector<int>>;

  const std::vector<int>& distances(int target_cell) const;
  int start_state(int agent) const;
  std::optional<Path> plan_single(int agent);
  long long delay_of(int agent) const;

  // initial_solution.cpp
  bool build_prioritized();
  bool build_delay_propagation(std::string* error);

  // neighbourhood.cpp
  std::vector<int> select_neighbourhood(int size, NeighbourhoodStrategy strategy);
  void order_group(std::vector<int>& group, ReplanOrder order);

  std::shared_ptr<const RailGraph> graph_;
  std::shared_ptr<const DistanceTable> distances_;
  std::vector<AgentSpec> agents_;
  int current_time_;
  int horizon_;

  std::vector<int> active_;     // indices of trains that still need a plan
  std::vector<int> free_flow_;  // earliest possible arrival of each train alone
  std::vector<Path> paths_;
  ReservationTable reservations_;
  Random random_;

  long long sum_of_costs_ = 0;
  long long initial_delay_ = 0;
  double initial_seconds_ = 0.0;
  double segment_seconds_ = 0.0;
  int iterations_ = 0;
  int max_expansions_ = 2000000;
  bool initialized_ = false;
};

}  // namespace rail_recovery
