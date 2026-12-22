// bindings_prices.cpp
//
// Purpose:
//   Expose the price tables and the two priced searches to Python, so that
//   tests can check them apart from the pricing loop.
//
// Inputs:
//   The _lns_core module being built.
//
// Outputs:
//   The PriceTable and SectionPrices classes and find_priced_path().
//
// Example:
//   >>> table = _lns_core.PriceTable(graph, 0, 1.0, False)
//   >>> table.insert(path)
//   >>> table.move_cost(from_cell, to_cell, time)

#include <cmath>
#include <memory>
#include <tuple>
#include <vector>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/priced_search.hpp"
#include "rail_recovery/pricing/section_prices.hpp"
#include "rail_recovery/pricing/timetable_start.hpp"

namespace py = pybind11;
using namespace rail_recovery;

namespace {

Cost to_cost(double value) {
  return static_cast<Cost>(std::llround(value * static_cast<double>(kCostUnit)));
}
double to_steps(Cost cost) { return static_cast<double>(cost) / static_cast<double>(kCostUnit); }

PricedTrain priced_train(const AgentSpec& agent, int index, int current_time,
                         const std::vector<int>* distances) {
  const bool off_map = agent.status == AgentStatus::kOffMap;
  return {index,        off_map, off_map ? agent.entry_state : agent.current_state,
          current_time, agent.earliest_move_time, agent.target_cell, distances};
}

// The cheapest path of one agent and its cost (travel time plus prices) in time steps.
std::tuple<Path, double> find_priced_path(const RailGraph& graph, const PriceTable& table,
                                          const SectionPrices* sections, const AgentSpec& agent,
                                          int index, int current_time, int horizon,
                                          SearchKind kind, bool forbid_clashes) {
  const std::vector<int> distances = graph.distances_to(agent.target_cell);
  const PricedTrain train = priced_train(agent, index, current_time, &distances);
  const auto run = [&](auto&& search) {
    search.use_sections(sections);
    Path path = search.find(train);
    return std::make_tuple(std::move(path), to_steps(search.last_cost()));
  };
  if (kind == SearchKind::kInterval) {
    IntervalSearch search(graph, table, horizon);
    search.forbid_clashes(forbid_clashes);
    return run(search);
  }
  return run(PricedSearch(graph, table, horizon));
}

}  // namespace

void bind_prices(py::module_& m) {
  py::class_<PriceTable>(m, "PriceTable")
      .def(py::init([](const RailGraph& graph, int first_time, double base_price, bool stay) {
             return PriceTable(graph, first_time, to_cost(base_price), stay);
           }),
           py::arg("graph"), py::arg("first_time"), py::arg("base_price"),
           py::arg("stay_at_target"))
      .def("insert", &PriceTable::insert, py::arg("path"))
      .def("erase", &PriceTable::erase, py::arg("path"))
      .def("move_cost",
           [](const PriceTable& table, int from, int to, int time) {
             return to_steps(table.move_cost(from, to, time));
           })
      .def("hold_cost", [](const PriceTable& table, int cell,
                           int time) { return to_steps(table.hold_cost(cell, time)); })
      .def("overloaded",
           [](const PriceTable& table) {
             std::vector<std::tuple<int, int, int>> resources;
             for (std::size_t k = 0; k < table.num_overloaded(); ++k) {
               const Resource& r = table.overloaded(k);
               resources.emplace_back(static_cast<int>(r.type), r.id, r.time);
             }
             return resources;
           })
      .def("raise_price",
           [](PriceTable& table, std::tuple<int, int, int> resource, double amount) {
             const auto [type, id, time] = resource;
             table.raise({static_cast<ResourceType>(type), id, time}, to_cost(amount));
           })
      .def("scale", &PriceTable::scale, py::arg("factor"));

  py::class_<SectionPrices>(m, "SectionPrices")
      .def(py::init([](const RailGraph& graph, const std::vector<AgentSpec>& agents,
                       double base_price, double hard_threshold) {
             std::vector<PricedTrain> trains;
             for (std::size_t i = 0; i < agents.size(); ++i) {
               trains.push_back(priced_train(agents[i], static_cast<int>(i), 0, nullptr));
             }
             return SectionPrices(graph, trains, to_cost(base_price), hard_threshold);
           }),
           py::arg("graph"), py::arg("agents"), py::arg("base_price"), py::arg("hard_threshold"))
      .def("insert", &SectionPrices::insert, py::arg("train"), py::arg("path"))
      .def("erase", &SectionPrices::erase, py::arg("train"))
      .def("meeting_cost",
           [](const SectionPrices& prices, int train, int from, int to, int time) {
             return to_steps(prices.meeting_cost(train, from, to, time));
           })
      .def("meeting_section", &SectionPrices::meeting_section)
      .def("raise_price", [](SectionPrices& prices, int section, int a, int b, double amount) {
        prices.raise(section, a, b, to_cost(amount));
      });

  m.def("find_priced_path", &find_priced_path, py::arg("graph"), py::arg("table"),
        py::arg("sections").none(true), py::arg("agent"), py::arg("index"),
        py::arg("current_time"), py::arg("horizon"), py::arg("kind"),
        py::arg("forbid_clashes") = false);
  m.def("shifted_timetable", &shifted_timetable, py::arg("agent"), py::arg("current_time"));
}
