// FindPath of adaptive resource pricing: the cheapest route when clashes cost money.
//
// Other trains' paths are not obstacles here. Using a resource they already
// use costs its price, so the search trades extra travel time against clashes
// (Algorithm 2 of the paper). Train rules come from the rail graph: a state is
// (cell, heading), so no train can turn freely. A train may also wait off the
// map before it enters, cannot move while it is broken down, and leaves the
// map at its target.
//
// Purpose:
//   Declare the priced A* and the beam search used for owners of hard targets.
//
// Inputs:
//   The rail graph, a PriceTable, one PricedTrain, a time horizon, and
//   optionally a per-cell heuristic that already contains hard-target prices.
//
// Outputs:
//   The cheapest Path (travel time plus prices), or an empty Path.
//
// Example:
//   PricedSearch search(graph, table, horizon);
//   Path path = search.find(train);

#pragma once

#include <cstdint>
#include <vector>

#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/pricing/section_prices.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class PricedSearch {
 public:
  PricedSearch(const RailGraph& graph, const PriceTable& prices, int horizon);

  // Adds the price of head-on meetings in single-track sections (our addition).
  void use_sections(const SectionPrices* sections) { sections_ = sections; }

  // `heuristic`: cost-to-go by cell, replacing the shortest distance where finite.
  Path find(const PricedTrain& train, const std::vector<Cost>* heuristic = nullptr);
  // Time-layered search that keeps only the best `width` nodes per time step.
  Path find_beam(const PricedTrain& train, int width);

  // Travel time plus prices of the last path found.
  Cost last_cost() const { return last_cost_; }
  long long expansions() const { return expansions_; }

 private:
  static constexpr int kOffMap = -1;

  struct Node {
    int state;  // kOffMap before the train enters the map
    int time;
    int parent;
    Cost g;  // time since the start plus prices paid
    Cost h;
  };
  // Best known g of every (state, time) reached: open addressing, cleared in O(1).
  struct Slot {
    std::uint64_t key = 0;
    std::uint32_t stamp = 0;
    Cost g = 0;
  };

  void start(const PricedTrain& train, const std::vector<Cost>* heuristic);
  Cost to_go(int state, int time) const;
  // Records `g` when it is the best so far for (state, time); false otherwise.
  bool improve(int state, int time, Cost g);
  bool is_current(const Node& node) const;
  std::uint64_t key(int state, int time) const;
  std::size_t find_slot(std::uint64_t key) const;
  void grow();
  // Calls visit(next_state, cost) for every legal action of `node`.
  template <typename Visit>
  void for_each_action(const Node& node, Visit visit) const;
  Path path_to(int node) const;

  const RailGraph& graph_;
  const PriceTable& prices_;
  int horizon_;
  bool merge_headings_;
  const SectionPrices* sections_ = nullptr;
  const PricedTrain* train_ = nullptr;
  const std::vector<Cost>* heuristic_ = nullptr;
  Cost last_cost_ = 0;
  std::vector<Node> nodes_;
  std::vector<Slot> slots_;
  std::uint32_t stamp_ = 0;
  std::size_t used_ = 0;
  long long expansions_ = 0;
};

}  // namespace rail_recovery
