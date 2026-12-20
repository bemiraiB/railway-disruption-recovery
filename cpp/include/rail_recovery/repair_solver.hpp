// One-shot anytime MAPF-LNS replanner with a fixed action.
//
// Purpose:
//   Keep the original single-call interface used by the baseline sweep and
//   the scenario generator: build a feasible plan and improve it with one
//   fixed group size, neighbourhood rule and replanning order until a time or
//   iteration limit, logging every improvement. It is a thin loop over an
//   LnsSession (see lns_session.hpp).
//
// Inputs:
//   A rail graph, one AgentSpec per train, the current time and a horizon;
//   then an InitialSolution choice and LnsSettings for each solve() call.
//
// Outputs:
//   A SolveResult with the best plan, its delays and the anytime curve.
//
// Example:
//   RepairSolver solver(graph, agents, /*current_time=*/12, /*horizon=*/600);
//   LnsSettings settings;
//   settings.group_size = 16;
//   settings.time_budget_seconds = 5.0;
//   SolveResult result = solver.solve(InitialSolution::kDelayPropagation, settings);

#pragma once

#include <memory>
#include <vector>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/types.hpp"

namespace rail_recovery {

class RepairSolver {
 public:
  // `horizon` is the latest time step a single-train search may use. It is
  // extended automatically when the initial solution ends later. Throws
  // std::invalid_argument for invalid trains, as LnsSession does.
  RepairSolver(std::shared_ptr<const RailGraph> graph, std::vector<AgentSpec> agents,
               int current_time, int horizon);

  // Each call starts from scratch on a fresh copy of the prototype session.
  SolveResult solve(InitialSolution initial, const LnsSettings& settings) const;

  int current_time() const { return prototype_.current_time(); }
  int horizon() const { return prototype_.horizon(); }
  const std::vector<AgentSpec>& agents() const { return prototype_.agents(); }

 private:
  LnsSession prototype_;
};

}  // namespace rail_recovery
