// Python bindings for the rail_recovery C++ core (module rail_recovery._lns_core).
//
// Purpose:
//   Expose the rail graph, the value types, the one-shot RepairSolver and the
//   step-wise LnsSession to Python with pybind11.
//
// Inputs:
//   Python objects: numpy transition masks, AgentSpec lists, settings and
//   segment requests.
//
// Outputs:
//   Python classes and enums mirroring the C++ API; long-running calls
//   release the GIL so worker threads can run in parallel.
//
// Example:
//   >>> from rail_recovery import _lns_core
//   >>> session = _lns_core.LnsSession(graph, agents, 0, 200, 7)
//   >>> session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, 2000000)
//   >>> result = session.run(_lns_core.SegmentRequest())

#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <cstdint>
#include <limits>
#include <memory>
#include <string>
#include <vector>

#include "rail_recovery/lns_session.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/repair_solver.hpp"
#include "rail_recovery/types.hpp"

namespace py = pybind11;
using namespace rail_recovery;

namespace {

std::shared_ptr<RailGraph> make_graph(int height, int width,
                                      const py::array_t<std::uint8_t, py::array::c_style |
                                                                          py::array::forcecast>&
                                          transitions) {
  const auto* data = transitions.data();
  std::vector<std::uint8_t> masks(data, data + transitions.size());
  return std::make_shared<RailGraph>(height, width, std::move(masks));
}

}  // namespace

void bind_ordering(py::module_& m);  // bindings_ordering.cpp
void bind_pricing(py::module_& m);  // bindings_pricing.cpp
void bind_prices(py::module_& m);
void bind_recovery(py::module_& m);  // bindings_recovery.cpp

PYBIND11_MODULE(_lns_core, m) {
  m.doc() = "C++ core of rail_recovery: anytime MAPF-LNS replanning for Flatland disruptions.";

  m.def(
      "version", []() { return std::string(RAIL_RECOVERY_CORE_VERSION); },
      "Return the version of the compiled core.");

  py::enum_<AgentStatus>(m, "AgentStatus")
      .value("OFF_MAP", AgentStatus::kOffMap)
      .value("ON_MAP", AgentStatus::kOnMap)
      .value("DONE", AgentStatus::kDone);

  py::enum_<InitialSolution>(m, "InitialSolution")
      .value("PRIORITIZED_PLANNING", InitialSolution::kPrioritizedPlanning)
      .value("DELAY_PROPAGATION", InitialSolution::kDelayPropagation)
      .value("PUSH_AND_SWAP", InitialSolution::kPushAndSwap);

  py::enum_<NeighbourhoodStrategy>(m, "NeighbourhoodStrategy")
      .value("RANDOM", NeighbourhoodStrategy::kRandom)
      .value("DELAY_BASED", NeighbourhoodStrategy::kDelayBased)
      .value("AGENT_BASED", NeighbourhoodStrategy::kAgentBased)
      .value("MAP_BASED", NeighbourhoodStrategy::kMapBased)
      .value("ADAPTIVE", NeighbourhoodStrategy::kAdaptive)
      .value("DELAY_WALK", NeighbourhoodStrategy::kDelayWalk);

  py::enum_<SearchMode>(m, "SearchMode")
      .value("ORIGINAL", SearchMode::kOriginal)
      .value("LEGACY", SearchMode::kLegacy);

  py::enum_<ReplanOrder>(m, "ReplanOrder")
      .value("RANDOM", ReplanOrder::kRandom)
      .value("MOST_DELAYED_FIRST", ReplanOrder::kMostDelayedFirst)
      .value("SHORTEST_ROUTE_FIRST", ReplanOrder::kShortestRouteFirst)
      .value("AGENT_ID", ReplanOrder::kAgentId)
      .value("LONGEST_ROUTE_FIRST", ReplanOrder::kLongestRouteFirst);

  py::class_<RailGraph, std::shared_ptr<RailGraph>>(m, "RailGraph")
      .def(py::init(&make_graph), py::arg("height"), py::arg("width"), py::arg("transitions"),
           "Build the graph from height * width * 4 transition bitmasks.")
      .def_property_readonly("height", &RailGraph::height)
      .def_property_readonly("width", &RailGraph::width)
      .def_property_readonly("num_states", &RailGraph::num_states)
      .def("successors", &RailGraph::successors, py::arg("state"))
      .def("distances_to", &RailGraph::distances_to, py::arg("target_cell"));

  py::class_<Path>(m, "Path")
      .def(py::init<>())
      .def(py::init([](int start_time, std::vector<int> states) {
             Path path;
             path.start_time = start_time;
             path.states = std::move(states);
             return path;
           }),
           py::arg("start_time"), py::arg("states"))
      .def_readwrite("start_time", &Path::start_time)
      .def_readwrite("states", &Path::states)
      .def_property_readonly("arrival_time", &Path::arrival_time)
      .def("state_at", &Path::state_at, py::arg("time"))
      .def("__len__", [](const Path& path) { return path.states.size(); });

  py::class_<AgentSpec>(m, "AgentSpec")
      .def(py::init<>())
      .def_readwrite("id", &AgentSpec::id)
      .def_readwrite("status", &AgentSpec::status)
      .def_readwrite("current_state", &AgentSpec::current_state)
      .def_readwrite("entry_state", &AgentSpec::entry_state)
      .def_readwrite("target_cell", &AgentSpec::target_cell)
      .def_readwrite("earliest_move_time", &AgentSpec::earliest_move_time)
      .def_readwrite("reference_path", &AgentSpec::reference_path)
      .def_readwrite("reference_time", &AgentSpec::reference_time);

  py::class_<LnsSettings>(m, "LnsSettings")
      .def(py::init<>())
      .def_readwrite("time_budget_seconds", &LnsSettings::time_budget_seconds)
      .def_readwrite("max_iterations", &LnsSettings::max_iterations)
      .def_readwrite("group_size", &LnsSettings::group_size)
      .def_readwrite("neighbourhood", &LnsSettings::neighbourhood)
      .def_readwrite("replan_order", &LnsSettings::replan_order)
      .def_readwrite("mode", &LnsSettings::mode)
      .def_readwrite("replan_seconds", &LnsSettings::replan_seconds)
      .def_readwrite("seed", &LnsSettings::seed)
      .def_readwrite("stop_at_zero_delay", &LnsSettings::stop_at_zero_delay)
      .def_readwrite("max_expansions_per_search", &LnsSettings::max_expansions_per_search);

  py::class_<AnytimePoint>(m, "AnytimePoint")
      .def_readonly("elapsed_seconds", &AnytimePoint::elapsed_seconds)
      .def_readonly("iteration", &AnytimePoint::iteration)
      .def_readonly("total_delay", &AnytimePoint::total_delay)
      .def_readonly("sum_of_costs", &AnytimePoint::sum_of_costs);

  py::class_<SolveResult>(m, "SolveResult")
      .def_readonly("success", &SolveResult::success)
      .def_readonly("message", &SolveResult::message)
      .def_readonly("curve", &SolveResult::curve)
      .def_readonly("iterations", &SolveResult::iterations)
      .def_readonly("accepted_iterations", &SolveResult::accepted_iterations)
      .def_readonly("failed_iterations", &SolveResult::failed_iterations)
      .def_readonly("runtime_seconds", &SolveResult::runtime_seconds)
      .def_readonly("initial_solution_seconds", &SolveResult::initial_solution_seconds)
      .def_readonly("initial_delay", &SolveResult::initial_delay)
      .def_readonly("final_delay", &SolveResult::final_delay)
      .def_readonly("sum_of_costs", &SolveResult::sum_of_costs)
      .def_readonly("paths", &SolveResult::paths)
      .def_readonly("free_flow_arrivals", &SolveResult::free_flow_arrivals);

  py::enum_<LnsSearch>(m, "LnsSearch")
      .value("TIME_STEP", LnsSearch::kTimeStep)
      .value("INTERVAL", LnsSearch::kInterval);

  py::class_<SegmentRequest>(m, "SegmentRequest")
      .def(py::init<>())
      .def_readwrite("search", &SegmentRequest::search)
      .def_readwrite("group_size", &SegmentRequest::group_size)
      .def_readwrite("neighbourhood", &SegmentRequest::neighbourhood)
      .def_readwrite("order", &SegmentRequest::order)
      .def_readwrite("mode", &SegmentRequest::mode)
      .def_readwrite("replan_seconds", &SegmentRequest::replan_seconds)
      .def_readwrite("max_seconds", &SegmentRequest::max_seconds)
      .def_readwrite("max_iterations", &SegmentRequest::max_iterations)
      .def_readwrite("stop_at_zero_delay", &SegmentRequest::stop_at_zero_delay);

  py::class_<SegmentResult>(m, "SegmentResult")
      .def_readonly("iterations", &SegmentResult::iterations)
      .def_readonly("accepted", &SegmentResult::accepted)
      .def_readonly("failed", &SegmentResult::failed)
      .def_readonly("skipped", &SegmentResult::skipped)
      .def_readonly("delay_before", &SegmentResult::delay_before)
      .def_readonly("delay_after", &SegmentResult::delay_after)
      .def_readonly("seconds", &SegmentResult::seconds)
      .def_readonly("improvements", &SegmentResult::improvements);

  bind_ordering(m);
  bind_pricing(m);
  bind_prices(m);
  bind_recovery(m);

  py::class_<LnsSession>(m, "LnsSession")
      .def(py::init<std::shared_ptr<const RailGraph>, std::vector<AgentSpec>, int, int,
                    std::uint64_t, bool>(),
           py::arg("graph"), py::arg("agents"), py::arg("current_time"), py::arg("horizon"),
           py::arg("seed"), py::arg("stay_at_target") = false)
      .def("initialize", &LnsSession::initialize, py::arg("initial"),
           py::arg("max_expansions_per_search"), py::arg("mode") = SearchMode::kOriginal,
           py::arg("max_seconds") = std::numeric_limits<double>::infinity(),
           py::call_guard<py::gil_scoped_release>(),
           "Build the first feasible plan; raises RuntimeError when none is found.")
      .def("initialize_with_plan", &LnsSession::initialize_with_plan, py::arg("cells"),
           py::arg("max_expansions_per_search"), py::arg("mode") = SearchMode::kOriginal,
           "Start from a conflict-free plan made elsewhere: one cell list per train.")
      .def("run", &LnsSession::run, py::arg("request"),
           py::call_guard<py::gil_scoped_release>(),
           "Run LNS iterations with one action until a limit in the request is reached.")
      .def("run_ordering", &LnsSession::run_ordering, py::arg("request"),
           py::call_guard<py::gil_scoped_release>())
      .def("run_recovery", &LnsSession::run_recovery, py::arg("request"),
           py::call_guard<py::gil_scoped_release>())
      .def("run_pricing", &LnsSession::run_pricing, py::arg("request"),
           py::call_guard<py::gil_scoped_release>(),
           "Rebuild the plan by pricing clashes (MAPF-ARP); keep it when it has less delay.")
      .def("reseed", &LnsSession::reseed, py::arg("seed"))
      .def("clone", [](const LnsSession& session) { return LnsSession(session); },
           "Return an independent copy that continues from the same state.")
      .def("__copy__", [](const LnsSession& session) { return LnsSession(session); })
      .def_property_readonly("total_delay", &LnsSession::total_delay)
      .def_property_readonly("initial_delay", &LnsSession::initial_delay)
      .def_property_readonly("sum_of_costs", &LnsSession::sum_of_costs)
      .def_property_readonly("train_delays", &LnsSession::train_delays)
      .def_property_readonly("num_active", &LnsSession::num_active)
      .def_property_readonly("iterations", &LnsSession::iterations)
      .def_property_readonly("elapsed_seconds", &LnsSession::elapsed_seconds)
      .def_property_readonly("initial_solution_seconds", &LnsSession::initial_solution_seconds)
      .def_property_readonly("initialized", &LnsSession::initialized)
      .def_property_readonly("horizon", &LnsSession::horizon)
      .def_property_readonly("paths", &LnsSession::paths)
      .def_property_readonly("free_flow", &LnsSession::free_flow)
      .def_property_readonly("stay_at_target", &LnsSession::stay_at_target)
      .def_property_readonly("adaptive_weights", &LnsSession::adaptive_weights);

  py::class_<RepairSolver>(m, "RepairSolver")
      .def(py::init<std::shared_ptr<const RailGraph>, std::vector<AgentSpec>, int, int>(),
           py::arg("graph"), py::arg("agents"), py::arg("current_time"), py::arg("horizon"))
      .def("solve", &RepairSolver::solve, py::arg("initial"), py::arg("settings"),
           py::call_guard<py::gil_scoped_release>(),
           "Build an initial plan and improve it with LNS until a limit is reached.")
      .def_property_readonly("current_time", &RepairSolver::current_time)
      .def_property_readonly("horizon", &RepairSolver::horizon);
}
