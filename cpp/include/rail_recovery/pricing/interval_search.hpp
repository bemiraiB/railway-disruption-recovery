// The priced search on time intervals: the same optimum as PricedSearch, faster.
//
// Step-by-step A* visits a cell once for every time step a train could wait
// there. While nobody else uses the cell, those visits only differ in time.
// Following safe-interval path planning (Phillips and Likhachev, 2011), this
// search keeps one node per state and price-free waiting interval, and steps
// through single time steps only where waiting costs a price. A node that
// arrives no later and has paid no more than another one in the same interval
// makes the other one useless. Arrivals in later intervals are put off until
// their lower bound comes up in the queue. The cost of the path found is exactly the one
// step-by-step A* finds; the tests compare the two.
//
// Purpose:
//   Declare the interval version of the paper's FindPath.
//
// Inputs:
//   The rail graph, the prices, one PricedTrain and optionally a per-cell
//   heuristic that already contains hard-target prices.
//
// Outputs:
//   The cheapest Path (travel time plus prices), or an empty Path.
//
// Example:
//   IntervalSearch search(graph, table, horizon);
//   Path path = search.find(train);

#pragma once

#include <cstdint>
#include <vector>

#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/pricing/section_prices.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class IntervalSearch {
 public:
  IntervalSearch(const RailGraph& graph, const PriceTable& prices, int horizon);

  // When on, a priced step is not allowed at any price: the search returns the earliest
  // arrival that clashes with nobody in the table, or an empty Path.
  void forbid_clashes(bool forbid) { forbid_clashes_ = forbid; }
  void use_sections(const SectionPrices* sections) { sections_ = sections; }
  // Per cell, the first time step a train may arrive on it (null: always). Used to keep
  // trains out of the cell of a broken-down train until it can move again.
  void use_walls(const std::vector<int>* open_from) { open_from_ = open_from; }
  // Only routes that cost less than `limit` count; the search is faster with a tight one.
  Path find(const PricedTrain& train, const std::vector<Cost>* heuristic = nullptr,
            Cost limit = kInfiniteCost);
  // Travel time plus prices of the last path found.
  Cost last_cost() const { return last_cost_; }
  long long expansions() const { return expansions_; }

 private:
  static constexpr int kOffMap = -1;

  struct Node {
    int state;  // kOffMap before the train enters the map
    int time;   // arrival time in `state`
    int parent;
    int interval_end;  // first later time at which staying costs a price
    Cost paid;         // prices paid so far
  };
  // Arrivals of node `from` in `to` from `time` to `last` that are still to be generated.
  struct Pending {
    int from;
    int to;
    int time;
    int last;
  };
  struct QueueEntry {
    Cost f;
    int time;
    int node;  // index in nodes_, or ~index in pending_
  };
  // Lowest f first; among equal f the later time, i.e. the node closer to the target.
  struct QueueOrder {
    bool operator()(const QueueEntry& a, const QueueEntry& b) const {
      if (a.f != b.f) return a.f > b.f;
      if (a.time != b.time) return a.time < b.time;
      return a.node < b.node;
    }
  };
  // Queued nodes of one state and waiting interval, as a linked list.
  struct Kept {
    int time;
    Cost paid;
    int next;
  };
  struct Slot {
    std::uint64_t key = 0;
    std::uint32_t stamp = 0;
    int head = -1;
  };

  Cost to_go(int state, int time) const;
  // First time after `time` at which staying in `state` costs a price.
  int next_priced_time(int state, int time) const;
  Cost step_cost(int from, int to, int time) const;
  // Lower bound of any route that arrives in `state` at `time` or later.
  Cost bound(int state, int time, Cost paid) const {
    return (time - train_->start_time) * kCostUnit + paid + to_go(state, time);
  }
  void enqueue(const QueueEntry& entry);
  // Queues a node unless another one makes it useless.
  void push(int state, int time, int interval_end, int parent, Cost paid);
  // Queues the useful arrivals whose bound is at most `limit`, and puts off the rest.
  void push_arrivals(Pending arrivals, Cost limit);
  void expand(int index, Cost f);
  // Whether an entry of the slot arrives no later and has paid no more.
  // Whether a better node of the same slot was queued after this one.
  bool outdated(const Node& node) const;
  bool dominated(const Slot& slot, int time, Cost paid) const;
  std::size_t find_slot(std::uint64_t key) const;
  // The slot of a state and interval, claimed when it is new.
  Slot& claim_slot(std::uint64_t key);
  std::uint64_t key(int state, int interval_end) const;
  Path path_to(int node) const;

  const RailGraph& graph_;
  const PriceTable& prices_;
  const SectionPrices* sections_ = nullptr;
  const std::vector<int>* open_from_ = nullptr;
  int horizon_;
  bool merge_headings_;
  bool forbid_clashes_ = false;
  const PricedTrain* train_ = nullptr;
  const std::vector<Cost>* heuristic_ = nullptr;
  Cost best_ = 0;
  Cost last_cost_ = 0;
  int goal_ = -1;
  std::vector<Node> nodes_;
  std::vector<Pending> pending_;
  std::vector<QueueEntry> open_;
  std::vector<Kept> kept_;
  std::vector<Slot> slots_;
  std::uint32_t stamp_ = 0;
  std::size_t used_ = 0;
  long long expansions_ = 0;
};

}  // namespace rail_recovery
