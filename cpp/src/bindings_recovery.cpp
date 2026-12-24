// bindings_recovery.cpp
//
// Purpose:
//   Expose the request and result of the recovery step to Python.
//
// Inputs:
//   The _lns_core module being built.
//
// Outputs:
//   RecoveryMethod, RecoveryRequest and RecoveryResult classes.
//
// Example:
//   >>> request = _lns_core.RecoveryRequest()
//   >>> request.method = _lns_core.RecoveryMethod.SAFE_MIX
//   >>> result = session.run_recovery(request)

#include <pybind11/pybind11.h>

#include "rail_recovery/recovery/recovery_types.hpp"

namespace py = pybind11;
using namespace rail_recovery;

void bind_recovery(py::module_& m) {
  py::enum_<RecoveryMethod>(m, "RecoveryMethod")
      .value("SAFE_MIX", RecoveryMethod::kSafeMix)
      .value("PRICED_SAFE_MIX", RecoveryMethod::kPricedSafeMix)
      .value("COLLISION_SEARCH", RecoveryMethod::kCollisionSearch)
      .value("PARTIAL_REPLAN", RecoveryMethod::kPartialReplan);

  py::class_<RecoveryRequest>(m, "RecoveryRequest")
      .def(py::init<>())
      .def_readwrite("method", &RecoveryRequest::method)
      .def_readwrite("max_seconds", &RecoveryRequest::max_seconds)
      .def_readwrite("mixes", &RecoveryRequest::mixes)
      .def_readwrite("max_pushes", &RecoveryRequest::max_pushes)
      .def_readwrite("patience", &RecoveryRequest::patience)
      .def_readwrite("improve_seconds", &RecoveryRequest::improve_seconds)
      .def_readwrite("lowest_price", &RecoveryRequest::lowest_price)
      .def_readwrite("highest_price", &RecoveryRequest::highest_price)
      .def_readwrite("walls", &RecoveryRequest::walls)
      .def_readwrite("mix_every_seconds", &RecoveryRequest::mix_every_seconds)
      .def_readwrite("pricing", &RecoveryRequest::pricing)
      .def_readwrite("group_size", &RecoveryRequest::group_size);

  py::class_<RecoveryResult>(m, "RecoveryResult")
      .def_readonly("complete", &RecoveryResult::complete)
      .def_readonly("adopted", &RecoveryResult::adopted)
      .def_readonly("mixes", &RecoveryResult::mixes)
      .def_readonly("safe_paths", &RecoveryResult::safe_paths)
      .def_readonly("pushes", &RecoveryResult::pushes)
      .def_readonly("searches", &RecoveryResult::searches)
      .def_readonly("improve_rounds", &RecoveryResult::improve_rounds)
      .def_readonly("improve_kept", &RecoveryResult::improve_kept)
      .def_readonly("rounds", &RecoveryResult::rounds)
      .def_readonly("clashes_at_start", &RecoveryResult::clashes_at_start)
      .def_readonly("clashes_at_end", &RecoveryResult::clashes_at_end)
      .def_readonly("delay_before", &RecoveryResult::delay_before)
      .def_readonly("delay_after", &RecoveryResult::delay_after)
      .def_readonly("first_plan_seconds", &RecoveryResult::first_plan_seconds)
      .def_readonly("seconds", &RecoveryResult::seconds);
}
