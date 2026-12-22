// _mapf_lns: the first-plan solvers of the original MAPF-LNS code, called from Python.
//
// Purpose:
//   Run the authors' own first-plan solver (EECBS with factor 2, PPS or PP),
//   built unchanged from the third_party/mapf_lns submodule, and hand its plan
//   to our engine, which then runs the repair loop. Only this wrapper is ours;
//   the solvers stay under their original USC Research License (EECBS, PP) and
//   MIT (PPS), so a build with this module is for non-commercial use only.
//
// Inputs:
//   Map and scenario file paths, the number of agents, the solver name, a time
//   limit in seconds and a seed (passed to srand, as the reference driver does).
//
// Outputs:
//   A dict: "paths" (one list of cell ids, row * width + col, per agent) and
//   "seconds" (time to find the plan); RuntimeError when no plan is found.
//
// Example:
//   >>> from rail_recovery import _mapf_lns
//   >>> plan = _mapf_lns.first_plan("empty-32-32.map", "s.scen", 300, "EECBS", 60.0, 0)

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <cstdlib>
#include <stdexcept>
#include <string>
#include <vector>

#include "LNS.h"

namespace py = pybind11;

namespace {

struct FirstPlan {
  std::vector<std::vector<int>> paths;
  double seconds = 0;
  bool found = false;
};

FirstPlan solve(const std::string& map, const std::string& scen, int agents,
                const std::string& algorithm, double time_limit, int seed) {
  Instance instance(map, scen, agents);
  srand(seed);  // the reference driver seeds rand() right after loading
  PIBTPPS_option option{};
  option.windowSize = 5;  // the reference driver's defaults
  option.winPIBTSoft = true;
  // maxIterations 0: run() builds the first plan (retrying until the limit, like the
  // reference program) and stops before any LNS iteration.
  LNS lns(instance, time_limit, algorithm, "PP", "Adaptive", 8, 0, 0, option);
  FirstPlan result;
  result.found = lns.run();
  result.seconds = lns.initial_solution_runtime;
  if (result.found) {
    for (const Agent& agent : lns.agents) {
      std::vector<int> cells;
      for (const PathEntry& entry : agent.path) cells.push_back(entry.location);
      result.paths.push_back(std::move(cells));
    }
  }
  return result;
}

}  // namespace

PYBIND11_MODULE(_mapf_lns, m) {
  m.doc() = "First-plan solvers of the original MAPF-LNS code (non-commercial license).";
  m.def(
      "first_plan",
      [](const std::string& map, const std::string& scen, int agents,
         const std::string& algorithm, double time_limit, int seed) {
        if (algorithm != "EECBS" && algorithm != "PPS" && algorithm != "PP") {
          throw std::invalid_argument("algorithm must be EECBS, PPS or PP");
        }
        FirstPlan plan;
        {
          py::gil_scoped_release release;
          plan = solve(map, scen, agents, algorithm, time_limit, seed);
        }
        if (!plan.found || plan.seconds > time_limit) {
          throw std::runtime_error(algorithm + " found no first plan within the time limit");
        }
        py::dict out;
        out["paths"] = plan.paths;
        out["seconds"] = plan.seconds;
        return out;
      },
      py::arg("map"), py::arg("scenario"), py::arg("agents"), py::arg("algorithm"),
      py::arg("time_limit"), py::arg("seed") = 0,
      "Build a first plan with the original code's EECBS, PPS or PP solver.");
}
