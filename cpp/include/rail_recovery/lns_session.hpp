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
//   horizon, a random seed and whether agents stay at their targets (classic
//   MAPF; false for Flatland trains, which leave the map); then an
//   InitialSolution choice and a sequence of SegmentRequests. The adaptive
//   neighbourhood weights and the agent-based tabu list live in the session,
//   so they carry over from one segment to the next.
//
// Outputs:
//   A SegmentResult per run() call, and accessors for the current plans,
//   per-train delays, total delay and the session clock.
//
// Example:
//   LnsSession session(graph, agents, /*current_time=*/12, /*horizon=*/600, /*seed=*/0);
//   session.initialize(InitialSolution::kDelayPropagation, 2000000);
//   SegmentRequest request;  // MAPF-LNS rules (adaptive neighbourhoods) by default
//   request.group_size = 8;
//   request.max_seconds = 0.125;
//   SegmentResult result = session.run(request);
//   LnsSession rollout = session;  // independent clone

#pragma once

#include <array>
#include <cstdint>
#include <memory>
#include <limits>
#include <optional>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

#include "rail_recovery/ordering/ordering_types.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/random.hpp"
#include "rail_recovery/recovery/recovery_types.hpp"
#include "rail_recovery/reservation_table.hpp"
#include "rail_recovery/types.hpp"

namespace rail_recovery {

class IntervalSearch;

class LnsSession {
 public:
  // Throws std::invalid_argument when a train's target or start is invalid or unreachable.
  LnsSession(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
             int current_time, int horizon, std::uint64_t seed, bool stay_at_target = false);

  // Builds the first feasible plan and starts the session clock. Throws
  // std::runtime_error when no plan is found and std::logic_error when called twice.
  // `mode` and `max_seconds` only matter for prioritized planning: kOriginal retries
  // random orders until one succeeds or `max_seconds` pass.
  void initialize(InitialSolution initial, int max_expansions_per_search,
                  SearchMode mode = SearchMode::kOriginal,
                  double max_seconds = std::numeric_limits<double>::infinity());

  // Starts from a plan made elsewhere (for example the reference MAPF-LNS program's EECBS
  // plan): one cell sequence per train from the current time, indexed like the trains, empty
  // for trains that are done. The plan must be conflict-free; each sequence must start at the
  // train's cell, move only along tracks and end at its target. Throws std::invalid_argument
  // for a sequence that does not, and std::logic_error when called twice.
  void initialize_with_plan(const std::vector<std::vector<int>>& cells,
                            int max_expansions_per_search,
                            SearchMode mode = SearchMode::kOriginal);

  // Runs LNS iterations with one action until a limit is reached. Throws
  // std::logic_error before initialize() and std::invalid_argument for group_size < 1.
  SegmentResult run(const SegmentRequest& request);

  // Adaptive resource pricing (MAPF-ARP): builds a new plan for all trains by pricing
  // clashes, and replaces the current plan when the new one is feasible and has less total
  // delay. The current plan stays the fallback, so the session always holds a valid plan.
  // Before initialize() it builds the session's first plan, as in the paper.
  PricingResult run_pricing(const PricingRequest& request);

  // Makes a better first plan after a breakdown with the requested method (safe-mix or one
  // of its rivals) and adopts it when it has less delay. Needs initialize() with delay
  // propagation: that plan is the safe plan, and it stays when nothing better is found.
  RecoveryResult run_recovery(const RecoveryRequest& request);

  // Changes which train goes first where that lowers the total delay of the current plan.
  // Only for trains that leave the map at their target.
  OrderingResult run_ordering(const OrderingRequest& request);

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
  bool stay_at_target() const { return reservations_.stay_at_target(); }
  // Adaptive LNS weights of the agent-based, map-based and random rules.
  const std::array<double, 3>& adaptive_weights() const { return adaptive_weights_; }

 private:
  using DistanceTable = std::unordered_map<int, std::vector<int>>;

  const std::vector<int>& distances(int target_cell) const;
  int start_state(int agent) const;
  std::optional<Path> plan_single(int agent);
  long long delay_of(int agent) const;

  // initial_solution.cpp
  bool build_prioritized(SearchMode mode, double max_seconds);
  bool build_delay_propagation(std::string* error);
  bool build_push_and_swap(double max_seconds, std::string* error);
  // Turns cell sequences into paths and reserves them; false and `error` when one is invalid.
  bool adopt_cell_plans(const std::vector<int>& order,
                        const std::vector<std::vector<int>>& plans, std::string* error);
  void finish_initialize(double start_seconds);

  // lns_session.cpp: costs, horizon and flags once paths_ holds the first plan.
  void finish_first_plan();

  // pricing/session_pricing.cpp: what the priced search needs to know about active trains.
  PricedTrain priced_train(int agent, int index) const;
  std::vector<PricedTrain> priced_trains() const;

  // recovery/session_recovery.cpp: `plan` lists paths by position in active_.
  long long plan_delay(const std::vector<Path>& plan) const;
  bool adopt_if_better(std::vector<Path> plan);
  std::vector<Path> safe_mix(const RecoveryRequest& request, RecoveryResult* result);
  std::vector<Path> collision_search(const RecoveryRequest& request, RecoveryResult* result);
  std::vector<Path> push_repair(const RecoveryRequest& request, RecoveryResult* result);
  // recovery/partial_replan.cpp: works on the session's plan directly.
  void partial_replan(const RecoveryRequest& request, RecoveryResult* result);

  // pricing/clash_repair.cpp: makes a plan with a few clashes valid; false when it cannot.
  bool repair_clashes(const std::vector<PricedTrain>& trains, std::vector<Path>& plan,
                      const std::vector<std::vector<int>>& groups, double max_seconds);

  // lns_loop.cpp: replan `group` in order; true and `new_cost` when it is kept.
  bool replan_group(const std::vector<int>& group, const SegmentRequest& request,
                    long long old_cost, long long* new_cost, bool* failed);

  // neighbourhood.cpp (our own rules)
  std::vector<int> select_neighbourhood(int size, NeighbourhoodStrategy strategy,
                                        SearchMode mode);
  void order_group(std::vector<int>& group, ReplanOrder order);

  // neighbourhood_mapf_lns.cpp (the MAPF-LNS rules); an empty group means "no usable group"
  enum AdaptiveRule : int { kRuleAgentBased = 0, kRuleMapBased = 1, kRuleRandom = 2 };
  int choose_adaptive_rule();
  void update_adaptive_weight(int rule, long long improvement, int group_size);
  std::vector<int> agent_based_neighbourhood(int size);
  std::vector<int> map_based_neighbourhood(int size);
  std::vector<int> random_neighbourhood(int size);
  std::vector<int> delay_walk_neighbourhood(int size);
  int most_delayed_outside_tabu();
  std::vector<int> walk_group(int agent, int size);
  void random_walk(int agent, int index, std::set<int>& group, int size);
  void collect_intersection_agents(int cell, std::set<int>& group, int size);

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
  IntervalSearch* interval_search_ = nullptr;  // set while run() uses the interval search
  bool random_ties_ = false;  // break A* ties at random (kOriginal mode)

  // MAPF-LNS state that persists across iterations and segments.
  std::array<double, 3> adaptive_weights_{{1.0, 1.0, 1.0}};
  int last_rule_ = -1;
  std::vector<char> tabu_;  // agent-based rule: trains recently used as the seed train
  int tabu_count_ = 0;
  std::vector<int> intersections_;  // cells of degree >= 3, filled on first use
};

}  // namespace rail_recovery
