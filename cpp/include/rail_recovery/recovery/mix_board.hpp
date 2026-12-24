// The working plan of safe-mix: puts waiting trains back until nobody waits and nobody clashes.
//
// This is the step that always ends. It needs a safe plan: any plan without clashes. Trains on
// the board either have a path or wait. settle() places the waiting trains one by one:
//
//   1. on the fastest route that clashes with nobody;
//   2. else, at most max_pushes times per train, on the route that is cheapest when every
//      clash has a price; the trains in its way are taken out and wait;
//   3. else on its path in the safe plan, for good; again the trains in its way wait.
//
// Why it always ends: safe paths never clash with each other, so nobody ever takes out a train
// that is on its safe path. Step 2 happens at most max_pushes times per train and step 3 at most
// once, and between them the number of waiting trains falls.
//
// Purpose:
//   Declare the board that SafeMix (first plan) and MixImprover (better plans) share.
//
// Inputs:
//   The rail graph, the trains, optional breakdown walls, limits and a safe plan.
//
// Outputs:
//   A clash-free plan of all trains, unless the caller stops it early.
//
// Example:
//   MixBoard board(graph, trains, walls, options);
//   for (int k : kept) board.put(k, plan[k]);
//   bool done = board.settle(waiting, safe_plan, [] { return false; });

#pragma once

#include <algorithm>
#include <stdexcept>
#include <utility>
#include <vector>

#include "rail_recovery/pricing/interval_search.hpp"
#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/pricing/pricing_types.hpp"
#include "rail_recovery/rail_graph.hpp"
#include "rail_recovery/recovery/occupancy.hpp"

namespace rail_recovery {

// The clash price that makes a pushing train clash as little as possible.
constexpr double kFewestClashes = 100000.0;

struct MixOptions {
  int current_time = 0;
  int horizon = 0;
  int max_pushes = 0;
};

class MixBoard {
 public:
  // `walls` may be null. All references must outlive the board.
  MixBoard(const RailGraph& graph, const std::vector<PricedTrain>& trains,
           const std::vector<int>* walls, const MixOptions& options);
  MixBoard(const MixBoard&) = delete;  // members refer to each other
  MixBoard& operator=(const MixBoard&) = delete;

  void put(int train, Path path);
  void take_out(int train);
  // Takes out every train that clashes with `path` of `train` and adds them to `waiting`.
  void clear_way(const Path& path, int train, std::vector<int>& waiting);
  // Price of one clash while pushing, in time steps.
  void set_clash_price(double steps);
  // The route of `train` that is cheapest when clashes have a price. With `before`, only a
  // route whose arrival time plus prices is below it counts; empty when there is none.
  Path priced_route(int train, int before = -1);

  // Places all `waiting` trains; false when `stop()` said so first, with some still out.
  template <typename Stop>
  bool settle(std::vector<int> waiting, const std::vector<Path>& safe_plan, Stop stop) {
    std::fill(pushes_by_.begin(), pushes_by_.end(), 0);
    bool done = true;
    while (!waiting.empty()) {
      if (stop()) {
        done = false;
        break;
      }
      place_next(waiting, safe_plan);
    }
    unlock();
    return done;
  }

  const std::vector<Path>& plan() const { return plan_; }
  const Occupancy& occupancy() const { return occupancy_; }
  int safe_paths() const { return safe_paths_; }
  int pushes() const { return pushes_; }
  int searches() const { return searches_; }

 private:
  void place_next(std::vector<int>& waiting, const std::vector<Path>& safe_plan);
  // Makes every use of the safe path of a locked train unaffordable, or undoes that.
  void price_out(const Path& path, Cost amount);
  void lock(int train, const Path& path);
  void unlock();

  const std::vector<PricedTrain>& trains_;
  MixOptions options_;
  PriceTable table_;
  Occupancy occupancy_;
  IntervalSearch search_;
  std::vector<Path> plan_;
  std::vector<int> pushes_by_;
  std::vector<char> locked_;
  std::vector<int> locked_trains_;
  int safe_paths_ = 0;
  int pushes_ = 0;
  int searches_ = 0;
};

}  // namespace rail_recovery
