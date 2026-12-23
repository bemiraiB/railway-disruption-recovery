// bindings_ordering.cpp
//
// Purpose:
//   Expose the request and result of the train-order search to Python.
//
// Inputs:
//   The _lns_core module being built.
//
// Outputs:
//   OrderingRequest and OrderingResult classes.
//
// Example:
//   >>> request = _lns_core.OrderingRequest()
//   >>> request.max_seconds = 5.0
//   >>> result = session.run_ordering(request)

#include <pybind11/pybind11.h>

#include "rail_recovery/ordering/ordering_types.hpp"

namespace py = pybind11;
using namespace rail_recovery;

void bind_ordering(py::module_& m) {
  py::class_<OrderingRequest>(m, "OrderingRequest")
      .def(py::init<>())
      .def_readwrite("max_seconds", &OrderingRequest::max_seconds)
      .def_readwrite("max_moves", &OrderingRequest::max_moves)
      .def_readwrite("hot", &OrderingRequest::hot)
      .def_readwrite("cold", &OrderingRequest::cold)
      .def_readwrite("order_share", &OrderingRequest::order_share)
      .def_readwrite("reroute_share", &OrderingRequest::reroute_share)
      .def_readwrite("group", &OrderingRequest::group)
      .def_readwrite("push", &OrderingRequest::push)
      .def_readwrite("kick_share", &OrderingRequest::kick_share)
      .def_readwrite("kick_moves", &OrderingRequest::kick_moves)
      .def_readwrite("kick_cost", &OrderingRequest::kick_cost)
      .def_readwrite("delay_cap", &OrderingRequest::delay_cap)
      .def_readwrite("margin", &OrderingRequest::margin)
      .def_readwrite("self_check", &OrderingRequest::self_check);

  py::class_<OrderingResult>(m, "OrderingResult")
      .def_readonly("delay_before", &OrderingResult::delay_before)
      .def_readonly("delay_after", &OrderingResult::delay_after)
      .def_readonly("moves", &OrderingResult::moves)
      .def_readonly("kept", &OrderingResult::kept)
      .def_readonly("dropped", &OrderingResult::dropped)
      .def_readonly("kicks", &OrderingResult::kicks)
      .def_readonly("improvements", &OrderingResult::improvements)
      .def_readonly("seconds", &OrderingResult::seconds);
}
