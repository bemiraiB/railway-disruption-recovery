// RepairSolver: the one-shot solve() expressed as a single LnsSession segment.
//
// Purpose:
//   Reproduce the original solve() exactly (same random-number use, same
//   curve and limits) on top of the step-wise session, so the baseline sweep
//   and its golden tests are unchanged by the session refactor.
//
// Inputs:
//   An InitialSolution choice and LnsSettings.
//
// Outputs:
//   A SolveResult; failures are reported in result.message, not thrown.
//
// Example:
//   SolveResult result = solver.solve(InitialSolution::kPrioritizedPlanning, settings);
//   double first_time = result.curve.front().elapsed_seconds;

#include "rail_recovery/repair_solver.hpp"

#include <chrono>
#include <limits>
#include <stdexcept>
#include <utility>

namespace rail_recovery {

RepairSolver::RepairSolver(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
                           int current_time, int horizon)
    : prototype_(std::move(graph), std::move(agents), current_time, horizon, /*seed=*/0) {}

SolveResult RepairSolver::solve(InitialSolution initial, const LnsSettings& settings) const {
  if (settings.group_size < 1) throw std::invalid_argument("LnsSettings: group_size must be >= 1");

  const auto start = std::chrono::steady_clock::now();
  SolveResult result;
  LnsSession session = prototype_;
  session.reseed(settings.seed);
  try {
    session.initialize(initial, settings.max_expansions_per_search);
  } catch (const std::runtime_error& error) {
    result.success = false;
    result.message = error.what();
    result.runtime_seconds =
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    return result;
  }

  result.initial_delay = session.initial_delay();
  result.initial_solution_seconds = session.initial_solution_seconds();
  result.curve.push_back({result.initial_solution_seconds, 0, result.initial_delay,
                          session.sum_of_costs()});

  SegmentRequest request;
  request.group_size = settings.group_size;
  request.neighbourhood = settings.neighbourhood;
  request.order = settings.replan_order;
  request.max_iterations = settings.max_iterations;
  request.stop_at_zero_delay = settings.stop_at_zero_delay;
  request.max_seconds = settings.time_budget_seconds > 0
                            ? settings.time_budget_seconds - result.initial_solution_seconds
                            : std::numeric_limits<double>::infinity();
  SegmentResult segment = session.run(request);
  result.curve.insert(result.curve.end(), segment.improvements.begin(),
                      segment.improvements.end());

  result.success = true;
  result.iterations = segment.iterations;
  result.accepted_iterations = segment.accepted;
  result.failed_iterations = segment.failed;
  result.runtime_seconds = session.elapsed_seconds();
  result.final_delay = session.total_delay();
  result.sum_of_costs = session.sum_of_costs();
  result.paths = session.paths();
  result.free_flow_arrivals = session.free_flow();
  return result;
}

}  // namespace rail_recovery
