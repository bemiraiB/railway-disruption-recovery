// bindings_pricing.cpp
//
// Purpose:
//   Expose the request and result of adaptive resource pricing to Python.
//
// Inputs:
//   The _lns_core module being built.
//
// Outputs:
//   PricingStart, StagnationRule, PricingRequest and PricingResult classes.
//
// Example:
//   >>> request = _lns_core.PricingRequest()
//   >>> request.max_seconds = 10.0
//   >>> result = session.run_pricing(request)

#include <pybind11/pybind11.h>

#include "rail_recovery/pricing/pricing_types.hpp"

namespace py = pybind11;
using namespace rail_recovery;

void bind_pricing(py::module_& m) {
  py::enum_<PricingStart>(m, "PricingStart")
      .value("SCRATCH", PricingStart::kScratch)
      .value("TIMETABLE", PricingStart::kTimetable);

  py::enum_<SearchKind>(m, "SearchKind")
      .value("TIME_STEP", SearchKind::kTimeStep)
      .value("INTERVAL", SearchKind::kInterval);

  py::enum_<StagnationRule>(m, "StagnationRule")
      .value("REFERENCE_PROGRAM", StagnationRule::kReferenceProgram)
      .value("PAPER", StagnationRule::kPaper);

  py::class_<PricingRequest>(m, "PricingRequest")
      .def(py::init<>())
      .def_readwrite("start", &PricingRequest::start)
      .def_readwrite("search", &PricingRequest::search)
      .def_readwrite("stagnation_rule", &PricingRequest::stagnation_rule)
      .def_readwrite("base_price", &PricingRequest::base_price)
      .def_readwrite("price_increment", &PricingRequest::price_increment)
      .def_readwrite("stagnation_rounds", &PricingRequest::stagnation_rounds)
      .def_readwrite("perturbation_scale", &PricingRequest::perturbation_scale)
      .def_readwrite("replan_share", &PricingRequest::replan_share)
      .def_readwrite("hard_target_threshold", &PricingRequest::hard_target_threshold)
      .def_readwrite("beam_width", &PricingRequest::beam_width)
      .def_readwrite("section_prices", &PricingRequest::section_prices)
      .def_readwrite("section_base_price", &PricingRequest::section_base_price)
      .def_readwrite("hard_section_threshold", &PricingRequest::hard_section_threshold)
      .def_readwrite("repair_seconds", &PricingRequest::repair_seconds)
      .def_readwrite("max_seconds", &PricingRequest::max_seconds)
      .def_readwrite("max_rounds", &PricingRequest::max_rounds);

  py::class_<PricingResult>(m, "PricingResult")
      .def_readonly("feasible", &PricingResult::feasible)
      .def_readonly("repaired", &PricingResult::repaired)
      .def_readonly("adopted", &PricingResult::adopted)
      .def_readonly("rounds", &PricingResult::rounds)
      .def_readonly("searches", &PricingResult::searches)
      .def_readonly("expansions", &PricingResult::expansions)
      .def_readonly("perturbations", &PricingResult::perturbations)
      .def_readonly("overloads_at_start", &PricingResult::overloads_at_start)
      .def_readonly("overloads_at_end", &PricingResult::overloads_at_end)
      .def_readonly("delay_before", &PricingResult::delay_before)
      .def_readonly("delay_found", &PricingResult::delay_found)
      .def_readonly("delay_after", &PricingResult::delay_after)
      .def_readonly("start_seconds", &PricingResult::start_seconds)
      .def_readonly("seconds", &PricingResult::seconds);
}
