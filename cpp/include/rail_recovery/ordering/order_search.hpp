// Improves a finished plan by changing which train goes first.
//
// Three moves, all aimed at a wait that makes a late train later:
//   order    one of the two trains is moved past the other, with all orders this forces;
//   reroute  one of them is taken out and gets the best route through the gaps;
//   group    both (and others on the same chain of waits) are taken out and put back, the
//            waiting train first.
// A kick is an expensive order move followed by moves on the trains it delayed; the whole is
// judged at the end. Simulated annealing decides what is kept. Related methods for trains: the
// tabu search with rerouting of Corman, D'Ariano, Pacciarelli and Pranzo (2010).
//
// Purpose:
//   Run these moves on an OrderGraph within a time limit.
//
// Inputs:
//   The rail graph, one TrainTask and one clash-free Path per train, a random generator and an
//   OrderingRequest.
//
// Outputs:
//   An OrderingResult and the best plan, never worse than the plan given.
//
// Example:
//   OrderSearch search(rails, tasks, paths, random);
//   OrderingResult result = search.run(request);
//   std::vector<Path> better = search.best_paths();

#pragma once

#include <vector>

#include "rail_recovery/ordering/gap_search.hpp"
#include "rail_recovery/ordering/order_graph.hpp"
#include "rail_recovery/ordering/ordering_types.hpp"
#include "rail_recovery/random.hpp"

namespace rail_recovery {

class OrderSearch {
 public:
  OrderSearch(const RailGraph& rails, const std::vector<TrainTask>& tasks,
              const std::vector<Path>& paths, Random& random)
      : tasks_(tasks), random_(random), graph_(rails.num_cells(), tasks, paths),
        gaps_(rails, graph_) {
    put_back_left_out();
  }

  OrderingResult run(const OrderingRequest& request);
  std::vector<Path> best_paths() const { return graph_.best_paths(); }

 private:
  void put_back_left_out();  // throws std::runtime_error when a train finds no route
  bool put_back(int train, int push, int clearance = 0);
  bool pick_wait();  // fills before_, after_ and chain_
  bool step(const OrderingRequest& request, double heat, OrderingResult& result);
  bool kick(const OrderingRequest& request, double heat, OrderingResult& result);
  bool replan(const OrderingRequest& request, bool single);
  bool chance(double share);

  std::vector<TrainTask> tasks_;
  Random& random_;
  OrderGraph graph_;
  GapSearch gaps_;
  int delay_cap_ = 50;
  int before_ = -1;  // the use that is waited for, and the use that waits
  int after_ = -1;
  std::vector<int> chain_;  // every use that waits on the way of the late train
  std::vector<int> group_;
  std::vector<int> focus_;  // trains to choose from; empty: all
};

}  // namespace rail_recovery
