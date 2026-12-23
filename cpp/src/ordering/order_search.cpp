// order_search.cpp
//
// Purpose:
//   Implement the moves and the annealing loop of OrderSearch.
//
// Inputs:
//   See order_search.hpp.
//
// Outputs:
//   Counters of the run; the best plan stays in the graph.
//
// Example:
//   OrderingResult result = search.run(request);

#include "rail_recovery/ordering/order_search.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <stdexcept>

namespace rail_recovery {
namespace {
using Clock = std::chrono::steady_clock;
constexpr std::size_t kLongestChain = 100;
constexpr int kLongestWalk = 2000;
constexpr int kPutBackTries = 200;

double seconds_since(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}
}  // namespace

// A train that finds no route comes first in the next try, and a train that wants its cell next
// is planned again after it.
void OrderSearch::put_back_left_out() {
  if (graph_.left_out().empty()) return;
  std::vector<int> trains = graph_.left_out();
  for (int tries = 0; tries < kPutBackTries; ++tries) {
    const OrderGraph::Mark mark = graph_.mark();
    std::size_t done = 0;
    while (done < trains.size() && put_back(trains[done], /*push=*/0, /*clearance=*/1)) ++done;
    if (done == trains.size()) {
      graph_.commit();
      return;
    }
    graph_.undo(mark);
    const int failed = trains[done];
    std::rotate(trains.begin(), trains.begin() + static_cast<std::ptrdiff_t>(done),
                trains.begin() + static_cast<std::ptrdiff_t>(done) + 1);
    const int cell = state_cell(tasks_[static_cast<std::size_t>(failed)].start_state);
    const int next = graph_.user_behind(cell, -1);
    if (next < 0) continue;
    trains.push_back(graph_.train_of(next));
    graph_.take_out(trains.back());
  }
  throw std::runtime_error("OrderSearch: the trains of a rotation find no other routes");
}

bool OrderSearch::put_back(int train, int push, int clearance) {
  const std::vector<RouteStep>& route =
      gaps_.find(tasks_[static_cast<std::size_t>(train)], push, clearance);
  return !route.empty() && graph_.put_back(train, route) && graph_.settle();
}

bool OrderSearch::chance(double share) { return random_.uniform() < share; }

// Picks a late train by its delay, walks back along the steps that fix its arrival, and picks
// one of the waits on the way.
bool OrderSearch::pick_wait() {
  const int count = focus_.empty() ? graph_.num_trains() : static_cast<int>(focus_.size());
  const auto train = [&](int k) { return focus_.empty() ? k : focus_[static_cast<std::size_t>(k)]; };
  // Capped, so that one very late train does not get most of the attention.
  const auto weight = [&](int k) { return std::clamp(graph_.delay(train(k)), 0, delay_cap_); };
  long long sum = 0;
  for (int k = 0; k < count; ++k) sum += weight(k);
  if (sum == 0) return false;
  long long ticket = static_cast<long long>(random_.below(static_cast<std::uint64_t>(sum)));
  int chosen = 0;
  while (ticket >= weight(chosen)) ticket -= weight(chosen++);

  chain_.clear();
  int node = graph_.last(train(chosen));
  for (int k = 0; k < kLongestWalk && chain_.size() < kLongestChain; ++k) {
    const int start = graph_.time(node);
    const bool is_first = node == graph_.first(graph_.train_of(node));
    const bool own = !is_first && graph_.ready(node - 1) == start;
    const int other = graph_.cell(node) >= 0 ? graph_.user_before(node) : -1;
    const bool waits = !is_first && other >= 0 &&
                       graph_.train_of(other) != graph_.train_of(node) &&
                       graph_.time(other + 1) == start;
    // Following at one cell's distance is not a wait worth changing on its own, but the chain
    // may run through it.
    if (waits) chain_.push_back(node);
    if (waits && (!own || chance(0.5))) {
      node = other + 1;
    } else if (own) {
      --node;
    } else {
      break;
    }
  }
  if (chain_.empty()) return false;
  after_ = chain_[random_.below(chain_.size())];
  before_ = graph_.user_before(after_);
  while (chance(0.25)) {  // sometimes past more than one train
    const int further = graph_.user_before(before_);
    if (further < 0 || graph_.train_of(further) == graph_.train_of(after_)) break;
    before_ = further;
  }
  return true;
}

// Takes the chosen trains out and puts them back one by one.
bool OrderSearch::replan(const OrderingRequest& request, bool single) {
  const int waiting = graph_.train_of(after_);
  const int blocking = graph_.train_of(before_);
  if (single) {
    group_.assign(1, chance(0.5) ? blocking : waiting);
  } else {
    group_ = {waiting, blocking};
    const int most = std::max(2, request.group);
    const std::size_t size = 2 + random_.below(static_cast<std::uint64_t>(most - 1));
    for (int tries = 0; group_.size() < size && tries < 8; ++tries) {
      const int extra = graph_.train_of(chain_[random_.below(chain_.size())]);
      if (std::find(group_.begin(), group_.end(), extra) == group_.end()) group_.push_back(extra);
    }
  }
  for (const int train : group_) graph_.take_out(train);
  const int pushes[3] = {0, request.push / 4, request.push};
  for (const int train : group_) {
    if (!put_back(train, pushes[random_.below(3)])) return false;
  }
  return true;
}

bool OrderSearch::step(const OrderingRequest& request, double heat, OrderingResult& result) {
  if (!pick_wait()) return false;
  ++result.moves;
  const OrderGraph::Mark mark = graph_.mark();
  const long long old = graph_.total_delay();
  const double limit = -heat * std::log(1.0 - random_.uniform());
  graph_.set_limit(old + static_cast<long long>(limit) + request.margin);
  const double dice = random_.uniform();
  bool valid = true;
  if (dice < request.order_share) {
    const bool ahead = chance(0.5);
    graph_.pass(ahead ? after_ : before_, ahead ? before_ : after_, ahead);
    valid = graph_.settle();
  } else {
    valid = replan(request, dice < request.order_share + request.reroute_share);
  }
  if (!valid) ++result.dropped;
  if (!valid || static_cast<double>(graph_.total_delay() - old) > limit) {
    graph_.undo(mark);
    return false;
  }
  if (request.self_check) graph_.check();
  ++result.kept;
  return true;
}

bool OrderSearch::kick(const OrderingRequest& request, double heat, OrderingResult& result) {
  if (!pick_wait()) return false;
  ++result.kicks;
  const OrderGraph::Mark mark = graph_.mark();
  const long long old = graph_.total_delay();
  graph_.set_limit(old + request.kick_cost);
  const bool ahead = chance(0.5);
  graph_.pass(ahead ? after_ : before_, ahead ? before_ : after_, ahead);
  if (!graph_.settle()) {
    graph_.undo(mark);
    return false;
  }
  focus_ = graph_.trains_made_later();
  if (!focus_.empty()) {
    for (int i = 0; i < request.kick_moves && graph_.total_delay() >= old; ++i) {
      step(request, heat, result);
    }
    focus_.clear();
  }
  if (static_cast<double>(graph_.total_delay() - old) > heat) {
    graph_.undo(mark);
    return false;
  }
  return true;
}

OrderingResult OrderSearch::run(const OrderingRequest& request) {
  const Clock::time_point start = Clock::now();
  OrderingResult result;
  result.delay_before = graph_.best_delay();
  delay_cap_ = request.delay_cap;
  while (graph_.total_delay() > 0 &&
         (request.max_moves < 0 || result.moves + result.kicks < request.max_moves)) {
    const double by_time = seconds_since(start) / request.max_seconds;
    if (by_time >= 1.0) break;
    const double by_moves =
        request.max_moves > 0 ? static_cast<double>(result.moves) / request.max_moves : 0.0;
    const double done = std::min(1.0, std::max(by_time, by_moves));
    const double heat = request.hot * std::pow(request.cold / request.hot, done);
    const long long best = graph_.best_delay();
    const bool kept =
        chance(request.kick_share) ? kick(request, heat, result) : step(request, heat, result);
    if (!kept) continue;
    graph_.commit();
    if (graph_.best_delay() < best) ++result.improvements;
  }
  result.delay_after = graph_.best_delay();
  result.seconds = seconds_since(start);
  return result;
}

}  // namespace rail_recovery
