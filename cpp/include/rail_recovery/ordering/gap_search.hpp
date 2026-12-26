// The cheapest route of one train through the gaps between the others.
//
// Purpose:
//   Plan a train that was taken out of an OrderGraph. As in safe-interval path planning
//   (Phillips and Likhachev, 2011), waiting in a gap is not split into steps. The train may stay
//   up to `push` steps into the time of the next user of a cell; each such step costs one step
//   of delay, and settle() moves the other train back afterwards. With a `clearance` of one step
//   behind the train ahead, the route cannot become part of a ring of trains that all move on at
//   the same moment, which an OrderGraph does not allow.
//
// Inputs:
//   The rail graph, the order graph without the train, and the train's task.
//
// Outputs:
//   Route steps for OrderGraph::put_back; empty when there is no route.
//
// Example:
//   GapSearch search(rails, graph);
//   graph.put_back(train, search.find(task, /*push=*/50));

#pragma once

#include <vector>

#include "rail_recovery/ordering/order_graph.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

class GapSearch {
 public:
  GapSearch(const RailGraph& rails, OrderGraph& graph)
      : rails_(rails), graph_(graph), seen_(static_cast<std::size_t>(rails.num_states())),
        round_(static_cast<std::size_t>(rails.num_states()), 0) {}

  const std::vector<RouteStep>& find(const TrainTask& task, int push, int clearance = 0);

 private:
  struct Hop {
    int state;
    int after;   // the use that the train follows in this cell, -1: none
    int start;
    int parent;
    int paid;    // steps that other trains are pushed back
    int pushed;  // the use that was pushed back last, or -1
  };
  struct Entry {
    int cost;
    Hop hop;
  };
  // Lowest cost first; with equal cost the train that is further on.
  struct Later {
    bool operator()(const Entry& a, const Entry& b) const {
      return a.cost != b.cost ? a.cost > b.cost : a.hop.start < b.hop.start;
    }
  };

  void offer(const Hop& hop);
  void enter(int from, int state, int after);  // the first usable gap behind use `after` on
  int closes(int cell, int after) const;       // when the next user wants the cell
  bool first_visit(const Hop& hop);

  const RailGraph& rails_;
  OrderGraph& graph_;
  const TrainTask* task_ = nullptr;
  int push_ = 0;
  int clearance_ = 0;
  int leave_after_ = 1;  // steps the train has to stay in its first state
  std::vector<Hop> hops_;
  std::vector<Entry> heap_;
  std::vector<std::vector<int>> seen_;  // gaps already reached, per state
  std::vector<int> round_;              // search in which seen_ was last cleared
  int current_round_ = 0;
  std::vector<RouteStep> route_;
};

}  // namespace rail_recovery
