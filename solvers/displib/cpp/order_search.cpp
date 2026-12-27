// order_search.cpp: implementation of OrderSearch (see order_search.hpp).
#include "order_search.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <numeric>
#include <stdexcept>

namespace {
constexpr int kNone = -1;
constexpr int kUnlinked = -2;
constexpr int kFar = std::numeric_limits<int>::max() / 4;
constexpr int kLongestChain = 400;
constexpr double kExitWeight = 0.05;  // an earlier exit counts a little for a train in time
constexpr long long kSortEvery = 300;

template <class Heap, class Item, class Order>
void heap_add(Heap& heap, Item item, Order order) {
  heap.push_back(item);
  std::push_heap(heap.begin(), heap.end(), order);
}
}  // namespace

// ---------------------------------------------------------------- set-up

OrderSearch::OrderSearch(const Problem& problem, const std::vector<Plan>& plans, Random& random)
    : problem_(problem), random_(random), release_(problem.release) {
  double weights = 0.0;
  for (const Train& train : problem.trains) weights += train.weight;
  typical_ = weights / static_cast<double>(problem.trains.size());
  int nodes = 0;
  for (std::size_t i = 0; i < plans.size(); ++i) {
    // The longest route decides how many nodes a train can need.
    const auto& ops = problem.trains[i].ops;
    std::vector<int> steps(ops.size(), 1);
    for (std::size_t k = ops.size(); k-- > 0;) {
      for (const int next : ops[k].next) steps[k] = std::max(steps[k], 1 + steps[at(next)]);
    }
    base_.push_back(nodes);
    room_.push_back(steps[0]);
    nodes += steps[0];
    cells_.resize(at(nodes));
    for (int node = base_.back(); node < nodes; ++node) cell(at(node)).train = static_cast<int>(i);
  }
  const std::size_t n = at(nodes);
  length_.assign(plans.size(), 0);
  node_at_.assign(n, 0);
  head_.assign(at(problem.tracks), kNone);
  for (const Train& train : problem.trains) hint_.emplace_back(train.ops.size(), kNone);
  taken_.assign(at(problem.tracks), kNone);

  std::vector<std::vector<int>> uses(at(problem.tracks));
  for (std::size_t i = 0; i < plans.size(); ++i) {
    const Plan& plan = plans[i];
    length_[i] = static_cast<int>(plan.size());
    for (int k = 0; k < room_[i]; ++k) {
      const std::size_t node = at(base_[i] + k);
      const Step& step = plan[std::min(at(k), plan.size() - 1)];
      const Operation& op = problem.trains[i].ops[at(step.op)];
      cell(node).op = step.op;
      cell(node).duration = op.duration;
      cell(node).floor = op.earliest;
      cell(node).track = op.track;
      cell(node).time = step.start;
      if (k + 1 >= length_[i]) continue;
      const int track = problem.trains[i].ops[at(step.op)].track;
      if (track < 0) continue;
      const int previous = k > 0 ? cell(node - 1).use_of : kNone;
      const bool same = previous >= 0 && this->track(previous) == track;
      cell(node).use_of = same ? previous : static_cast<int>(node);
      cell(at(cell(node).use_of)).end = static_cast<int>(node) + 1;
      if (!same) uses[at(track)].push_back(static_cast<int>(node));
    }
  }
  // Clash-free plans: the order of (start, end) is the order on the track.
  for (std::size_t t = 0; t < uses.size(); ++t) {
    auto& list = uses[t];
    std::sort(list.begin(), list.end(), [&](int a, int b) {
      return std::pair(cell(at(a)).time, cell(at(cell(at(a)).end)).time) <
             std::pair(cell(at(b)).time, cell(at(cell(at(b)).end)).time);
    });
    int last = kNone;
    for (const int use : list) {
      cell(at(use)).before = last;
      cell(at(use)).behind = kNone;
      (last < 0 ? head_[t] : cell(at(last)).behind) = use;
      last = use;
    }
  }
  std::iota(node_at_.begin(), node_at_.end(), 0);
  std::stable_sort(node_at_.begin(), node_at_.end(),
                   [&](int a, int b) { return cell(at(a)).time < cell(at(b)).time; });
  for (std::size_t r = 0; r < n; ++r) cell(at(node_at_[r])).rank = static_cast<int>(r);
  for (std::size_t i = 0; i < plans.size(); ++i) score_ += late(static_cast<int>(i));

  // Exact hand-overs: some start times drop by a few seconds.
  low_ = 0;
  high_ = nodes - 1;
  touched_ = node_at_;
  if (!settle()) throw std::runtime_error("OrderSearch: the first timetable has a clash");
  log_.clear();
  best_score_ = std::numeric_limits<long long>::max();
  keep_best();
}

// ---------------------------------------------------------------- graph

long long OrderSearch::late(int train) const {
  const Train& spec = problem_.trains[at(train)];
  return exit_cost(spec, std::max(0, cell(at(last(train))).time - spec.due));
}

int OrderSearch::ending(int node) const {
  if (node == first(cell(at(node)).train)) return kNone;
  const int use = cell(at(node - 1)).use_of;
  return use >= 0 && cell(at(use)).end == node ? use : kNone;
}

int OrderSearch::earliest(int node) const {
  int start = cell(at(node)).floor;
  if (node != first(cell(at(node)).train)) {
    start = std::max(start, cell(at(node - 1)).time + cell(at(node - 1)).duration);
  }
  if (cell(at(node)).use_of == node) {
    const int other = cell(at(node)).before;
    if (other >= 0 && cell(at(other)).train != cell(at(node)).train) {
      start = std::max(start, cell(at(cell(at(other)).end)).time + release_);
    }
  }
  return start;
}

void OrderSearch::set_operation(int node, int op) {
  Cell& here = cell(at(node));
  const Operation& spec = problem_.trains[at(here.train)].ops[at(op)];
  set(here.op, op);
  set(here.duration, spec.duration);
  set(here.floor, spec.earliest);
  set(here.track, spec.track);
}

void OrderSearch::touch(int node) { touched_.push_back(node); }

// The arc from -> to must agree with the topological order; the part between is redone.
void OrderSearch::need(int from, int to) {
  const int a = cell(at(from)).rank;
  const int b = cell(at(to)).rank;
  if (a < b) return;
  if (high_ < low_) {
    low_ = b;
    high_ = a;
  } else {
    low_ = std::min(low_, b);
    high_ = std::max(high_, a);
  }
}

void OrderSearch::link_after(int use, int track, int before) {
  const int behind = before >= 0 ? cell(at(before)).behind : head_[at(track)];
  set(cell(at(use)).before, before);
  set(cell(at(use)).behind, behind);
  if (before >= 0) {
    set(cell(at(before)).behind, use);
    if (cell(at(before)).train != cell(at(use)).train) need(cell(at(before)).end, use);
  } else {
    set(head_[at(track)], use);
  }
  touch(use);
  if (behind >= 0) {
    set(cell(at(behind)).before, use);
    if (cell(at(behind)).train != cell(at(use)).train) need(cell(at(use)).end, behind);
    touch(behind);
  }
}

void OrderSearch::unlink(int use) {
  const int before = cell(at(use)).before;
  const int behind = cell(at(use)).behind;
  if (before >= 0) set(cell(at(before)).behind, behind);
  else set(head_[at(track(use))], behind);
  if (behind >= 0) {
    set(cell(at(behind)).before, before);
    touch(behind);
  }
  set(cell(at(use)).before, kUnlinked);
  set(cell(at(use)).behind, kUnlinked);
}

void OrderSearch::take_out(int train) {
  score_ -= late(train);
  for (int node = first(train); node < last(train); ++node) {
    if (cell(at(node)).use_of == node) unlink(node);
  }
  for (int node = first(train); node <= last(train); ++node) {
    set(cell(at(node)).use_of, kNone);
    set(cell(at(node)).end, kNone);
  }
  set(length_[at(train)], 0);
}

void OrderSearch::put_route(int train, const std::vector<Hop>& hops, int end) {
  int steps = 0;
  for (int i = end; i >= 0; i = hops[at(i)].parent) ++steps;
  set(length_[at(train)], steps);
  std::vector<int>& follow = pending_;  // the use that each new use follows
  follow.assign(at(steps), kNone);
  int node = first(train) + steps - 1;
  for (int i = end; i >= 0; i = hops[at(i)].parent, --node) {
    set_operation(node, hops[at(i)].op);
    set(cell(at(node)).time, hops[at(i)].start);
    follow[at(node - first(train))] = hops[at(i)].after;
  }
  for (node = first(train); node <= last(train); ++node) {
    touch(node);
    if (node == last(train)) break;
    need(node, node + 1);
    const int here = track(node);
    if (here < 0) continue;
    const int previous = node > first(train) ? cell(at(node - 1)).use_of : kNone;
    const int use = previous >= 0 && track(previous) == here ? previous : node;
    set(cell(at(node)).use_of, use);
    set(cell(at(use)).end, node + 1);
  }
  for (node = first(train); node < last(train); ++node) {
    if (cell(at(node)).use_of != node) continue;
    const int here = track(node);
    int before = follow[at(node - first(train))];
    // Behind an earlier use of the same train in the same gap.
    while (true) {
      const int next = before >= 0 ? cell(at(before)).behind : head_[at(here)];
      if (next < 0 || cell(at(next)).train != train) break;
      before = next;
    }
    link_after(node, here, before);
  }
  score_ += late(train);
}

bool OrderSearch::reorder() {
  if (high_ < low_) return true;
  const int low = low_;
  const int high = high_;
  low_ = 0;
  high_ = -1;
  const auto inside = [&](int node) {
    return cell(at(node)).rank >= low && cell(at(node)).rank <= high;
  };
  const auto other_before = [&](int node) {
    if (cell(at(node)).use_of != node) return kNone;
    const int use = cell(at(node)).before;
    return use >= 0 && cell(at(use)).train != cell(at(node)).train ? cell(at(use)).end : kNone;
  };
  window_.assign(node_at_.begin() + low, node_at_.begin() + high + 1);
  queue_.clear();
  for (const int node : window_) {
    int count = 0;
    if (in_route(node)) {
      if (node != first(cell(at(node)).train) && inside(node - 1)) ++count;
      const int other = other_before(node);
      if (other >= 0 && inside(other)) ++count;
    }
    cell(at(node)).degree = count;
    if (count == 0) queue_.push_back(node);
  }
  for (std::size_t k = 0; k < queue_.size(); ++k) {
    const int node = queue_[k];
    if (!in_route(node)) continue;
    const auto release = [&](int next) {
      if (inside(next) && --cell(at(next)).degree == 0) queue_.push_back(next);
    };
    if (node != last(cell(at(node)).train)) release(node + 1);
    const int use = ending(node);
    if (use < 0) continue;
    const int next = cell(at(use)).behind;
    if (next >= 0 && cell(at(next)).train != cell(at(use)).train) release(next);
  }
  if (queue_.size() != window_.size()) return false;
  for (std::size_t k = 0; k < queue_.size(); ++k) {
    const int rank = low + static_cast<int>(k);
    set(node_at_[at(rank)], queue_[k]);
    set(cell(at(queue_[k])).rank, rank);
  }
  return true;
}

void OrderSearch::push_ready(int node) {
  if (cell(at(node)).queued || !in_route(node)) return;
  cell(at(node)).queued = 1;
  heap_add(queue_, node, [&](int a, int b) { return cell(at(a)).rank > cell(at(b)).rank; });
}

bool OrderSearch::settle() {
  if (!reorder()) {
    touched_.clear();
    return false;
  }
  queue_.clear();
  for (const int node : touched_) push_ready(node);
  touched_.clear();
  bool valid = true;
  while (!queue_.empty()) {
    std::pop_heap(queue_.begin(), queue_.end(),
                  [&](int a, int b) { return cell(at(a)).rank > cell(at(b)).rank; });
    const int node = queue_.back();
    queue_.pop_back();
    cell(at(node)).queued = 0;
    if (!valid) continue;
    const int start = earliest(node);
    const int train = cell(at(node)).train;
    if (node == first(train) && start > cell(at(node)).floor) valid = false;
    if (start == cell(at(node)).time) continue;
    if (node == last(train)) {
      score_ -= late(train);
      set(cell(at(node)).time, start);
      score_ += late(train);
      if (score_ > give_up_) valid = false;
    } else {
      set(cell(at(node)).time, start);
      push_ready(node + 1);
    }
    const int use = ending(node);
    if (use >= 0 && cell(at(use)).behind >= 0) push_ready(cell(at(use)).behind);
  }
  return valid;
}

void OrderSearch::undo(std::size_t mark) {
  while (log_.size() > mark) {
    const Undo& item = log_.back();
    *item.where = item.old;
    log_.pop_back();
  }
  touched_.clear();
  low_ = 0;
  high_ = -1;
}

// Moves let the topological order drift away from the clock, which makes later parts to
// redo longer. Time order is also a valid topological order.
void OrderSearch::sort_by_time() {
  std::vector<int>& old = window_;
  old.resize(cells_.size());
  for (std::size_t n = 0; n < cells_.size(); ++n) old[n] = cell(n).rank;
  std::sort(node_at_.begin(), node_at_.end(), [&](int a, int b) {
    return std::pair(cell(at(a)).time, old[at(a)]) < std::pair(cell(at(b)).time, old[at(b)]);
  });
  for (std::size_t r = 0; r < node_at_.size(); ++r) cell(at(node_at_[r])).rank = static_cast<int>(r);
  copy_all_ = true;
}

void OrderSearch::keep_best() {
  if (score_ >= best_score_) return;
  best_score_ = score_;
  const auto copy = [&](std::size_t n) {
    best_[n] = {cell(n).op, cell(n).time, cell(n).rank};
  };
  if (copy_all_ || changed_.size() > cells_.size()) {
    best_.resize(cells_.size());
    for (std::size_t n = 0; n < cells_.size(); ++n) copy(n);
  } else {
    for (const int node : changed_) copy(at(node));
  }
  best_length_ = length_;
  copy_all_ = false;
  changed_.clear();
}

// Recalculates everything from the routes and the orders alone.
void OrderSearch::check() const {
  const auto fail = [](const char* what) {
    throw std::logic_error(std::string("OrderSearch self-check: ") + what);
  };
  long long sum = 0;
  for (std::size_t i = 0; i < length_.size(); ++i) sum += late(static_cast<int>(i));
  if (sum != score_) fail("score");
  int seen = 0;
  for (std::size_t t = 0; t < head_.size(); ++t) {
    int last_use = kNone;
    for (int use = head_[t]; use >= 0; use = cell(at(use)).behind) {
      ++seen;
      if (track(use) != static_cast<int>(t) || cell(at(use)).use_of != use) fail("track of a use");
      if (cell(at(use)).before != last_use) fail("links");
      if (last_use >= 0 && cell(at(last_use)).train != cell(at(use)).train) {
        if (cell(at(cell(at(last_use)).end)).rank >= cell(at(use)).rank) fail("order");
        if (cell(at(cell(at(last_use)).end)).time + release_ > cell(at(use)).time) fail("clash");
      }
      last_use = use;
    }
  }
  for (std::size_t n = 0; n < cells_.size(); ++n) {
    const int node = static_cast<int>(n);
    if (node_at_[at(cell(n).rank)] != node) fail("rank");
    if (!in_route(node)) continue;
    if (cell(n).use_of == node) --seen;
    if (earliest(node) != cell(n).time) fail("time");
    const int train = cell(n).train;
    if (node == last(train)) continue;
    if (cell(n).rank >= cell(n + 1).rank) fail("route order");
    const auto& next = op_of(node).next;
    if (std::find(next.begin(), next.end(), cell(n + 1).op) == next.end()) fail("route");
  }
  if (seen != 0) fail("a use is missing on its track");
}

// ---------------------------------------------------------------- moves

// Follows what holds a late train up, from its exit backwards. `chain` gets the uses that
// had to wait for the use before them; one of these hand-overs is chosen.
bool OrderSearch::pick(int cap, int& before, int& after, std::vector<int>& chain) {
  // Capped, so that one very late train does not get most of the attention.
  long long total = 0;
  const auto excess = [&](std::size_t i) {
    const Train& train = problem_.trains[i];
    const int more = cell(at(last(static_cast<int>(i)))).time - std::max(train.due, train.solo_exit);
    return exit_cost(train, std::clamp(more, 0, cap));
  };
  const auto trains = focus_.empty() ? length_.size() : focus_.size();
  const auto candidate = [&](std::size_t k) { return focus_.empty() ? k : at(focus_[k]); };
  for (std::size_t k = 0; k < trains; ++k) total += excess(candidate(k));
  if (total == 0) return false;
  long long ticket = static_cast<long long>(random_() % static_cast<std::uint64_t>(total));
  std::size_t chosen = 0;
  while (ticket >= excess(candidate(chosen))) ticket -= excess(candidate(chosen++));
  chosen = candidate(chosen);

  chain.clear();
  int node = last(static_cast<int>(chosen));
  for (int steps = 0; steps < 20 * kLongestChain && chain.size() < kLongestChain; ++steps) {
    const int start = cell(at(node)).time;
    const bool is_first = node == first(cell(at(node)).train);
    const bool own = !is_first && cell(at(node - 1)).time + cell(at(node - 1)).duration == start;
    const int other = cell(at(node)).use_of == node ? cell(at(node)).before : kNone;
    const bool waits = other >= 0 && cell(at(other)).train != cell(at(node)).train &&
                       cell(at(cell(at(other)).end)).time + release_ == start;
    if (waits) chain.push_back(node);
    if (waits && (!own || random_() % 2 == 0)) node = cell(at(other)).end;
    else if (own) node = node - 1;
    else break;
  }
  if (chain.empty()) return false;
  after = chain[random_() % chain.size()];
  before = cell(at(after)).before;
  // Sometimes past more than one train.
  while (random_() % 4 == 0) {
    const int further = cell(at(before)).before;
    if (further < 0 || cell(at(further)).train == cell(at(after)).train) break;
    before = further;
  }
  return true;
}

// Use `use` of the moved train has to pass `other`: remember the furthest one.
void OrderSearch::aim(int use, int other, bool ahead) {
  int& now = cell(at(use)).target;
  if (now >= 0 && (ahead ? cell(at(now)).rank <= cell(at(other)).rank : cell(at(now)).rank >= cell(at(other)).rank)) {
    return;
  }
  now = other;
  pending_.push_back(use);
}

// Closure of "use goes before (ahead) or after `other`": every hand-over that would close a
// circle with it is turned as well.
void OrderSearch::force(int use, int other, bool ahead) {
  const int train = cell(at(use)).train;
  pending_.clear();
  aim(use, other, ahead);
  std::vector<int>& stack = queue_;
  for (std::size_t k = 0; k < pending_.size(); ++k) {
    const int mine = pending_[k];
    // Steps of the moved train up to (from) this one can close a circle.
    const int limit = ahead ? cell(at(mine)).end : mine;
    const int bound = cell(at(limit)).rank;
    const auto visit = [&](int node) {
      if (cell(at(node)).train == train) return;
      if (ahead ? cell(at(node)).rank > bound : cell(at(node)).rank < bound) return;
      int& mark = cell(at(node)).mark;
      if (mark >= 0 && (ahead ? mark >= limit : mark <= limit)) return;
      if (mark < 0) marked_.push_back(node);
      mark = limit;
      stack.push_back(node);
    };
    const auto next_other = [&](int Cell::* link, int from) {
      int found = cell(at(from)).*link;
      while (found >= 0 && cell(at(found)).train == train) found = cell(at(found)).*link;
      return found >= 0 && cell(at(found)).train != cell(at(from)).train ? found : kNone;
    };
    stack.clear();
    visit(ahead ? cell(at(mine)).target : cell(at(cell(at(mine)).target)).end);
    while (!stack.empty()) {
      const int node = stack.back();
      stack.pop_back();
      const int passed = ahead ? ending(node) : (cell(at(node)).use_of == node ? node : kNone);
      if (passed >= 0) {
        // The uses of the moved train on this track that are on the wrong side now.
        for (int u = taken_[at(track(passed))]; u >= 0; u = cell(at(u)).degree) {
          const bool wrong = ahead ? u <= limit && cell(at(u)).rank > cell(at(passed)).rank
                                   : cell(at(u)).end >= limit && cell(at(u)).rank < cell(at(passed)).rank;
          if (wrong) aim(u, passed, ahead);
        }
      }
      if (ahead) {
        if (node != last(cell(at(node)).train)) visit(node + 1);
        if (passed >= 0) {
          const int next = next_other(&Cell::behind, passed);
          if (next >= 0) visit(next);
        }
      } else {
        if (node != first(cell(at(node)).train)) visit(node - 1);
        if (passed >= 0) {
          const int next = next_other(&Cell::before, passed);
          if (next >= 0) visit(cell(at(next)).end);
        }
      }
    }
  }
  for (const int node : marked_) cell(at(node)).mark = kNone;
  marked_.clear();
}

bool OrderSearch::move_order(int before, int after) {
  const bool ahead = random_() % 2 == 0;
  const int use = ahead ? after : before;
  const int other = ahead ? before : after;
  const int train = cell(at(use)).train;
  // The uses of the moved train, listed per track (`degree` is free here and holds the links).
  for (int node = first(train); node < last(train); ++node) {
    if (cell(at(node)).use_of != node) continue;
    int& list = taken_[at(track(node))];
    cell(at(node)).degree = list;
    list = node;
  }
  force(use, other, ahead);
  std::vector<int> moved;
  for (int node = first(train); node < last(train); ++node) {
    if (cell(at(node)).use_of != node) continue;
    taken_[at(track(node))] = kNone;
    if (cell(at(node)).target >= 0) moved.push_back(node);
  }
  for (const int node : moved) unlink(node);
  if (!ahead) std::reverse(moved.begin(), moved.end());
  for (const int node : moved) {
    const int neighbour = cell(at(node)).target;
    cell(at(node)).target = kNone;
    link_after(node, track(node), ahead ? cell(at(neighbour)).before : neighbour);
  }
  return settle();
}

// The last use of a track that is over (and the track open again) at `time`, or -1.
int OrderSearch::locate(int track, int time, int& hint) {
  const auto over = [&](int use) { return cell(at(cell(at(use)).end)).time + release_ <= time; };
  int use = hint;
  if (use < 0 || cell(at(use)).use_of != use || cell(at(use)).before == kUnlinked ||
      this->track(use) != track) {
    use = head_[at(track)];
  }
  if (use < 0) return kNone;
  if (over(use)) {
    while (cell(at(use)).behind >= 0 && over(cell(at(use)).behind)) use = cell(at(use)).behind;
  } else {
    while (use >= 0 && !over(use)) use = cell(at(use)).before;
  }
  if (use >= 0) hint = use;
  return use;
}

// Puts a train that was taken out back on its cheapest route through the gaps between the
// other trains. It may stay up to `push` seconds into the next train's time.
bool OrderSearch::insert(int train, int push) {
  const Train& spec = problem_.trains[at(train)];
  const auto later = [](const Entry& a, const Entry& b) { return a.f > b.f; };
  const auto closes = [&](int track, int after) {
    if (track < 0) return kFar;
    const int next = next_user(track, after);
    return next >= 0 ? cell(at(next)).time - release_ : kFar;
  };
  // Staying `late` seconds into the time of the next train costs that train's weight.
  const auto push_cost = [&](int late, int track, int after) {
    if (late <= 0) return 0.0;
    const int next = next_user(track, after);
    return static_cast<double>(late) * problem_.trains[at(cell(at(next)).train)].weight;
  };
  const auto offer = [&](int op, int after, int start, int parent, double paid, int pushed) {
    const Operation& there = spec.ops[at(op)];
    const int exit = std::max(start + there.to_go, there.exit_floor);
    const double f = spec.weight * (std::max(0, exit - spec.due) + kExitWeight * exit) + paid;
    heap_add(heap_, Entry{f, start, op, after, parent, paid, pushed}, later);
  };
  // Offers the first gap on the track of `next` from the one behind use `after` on that the
  // train can enter from hop `from`. Later gaps follow when this one has been looked at.
  const auto enter = [&](int from, int next, int after) {
    const Hop hop = hops_[at(from)];
    const Operation& op = spec.ops[at(hop.op)];
    const Operation& there = spec.ops[at(next)];
    const int ready = std::max(hop.start + op.duration, there.earliest);
    const int close = closes(op.track, hop.after);
    const int leave_by = close >= kFar ? kFar : close + push;
    while (true) {
      const int opens = after >= 0 ? cell(at(cell(at(after)).end)).time + release_ : 0;
      const int start = std::max(ready, opens);
      if (start > leave_by) return;
      const int shut = closes(there.track, after);
      // Ahead of a pushed train here and behind it further on would be a deadlock.
      const int pushed = start > close ? next_user(op.track, hop.after) : hop.pushed;
      const bool circle =
          pushed >= 0 && after > pushed && cell(at(after)).train == cell(at(pushed)).train;
      if (!circle && (shut >= kFar || start + there.duration <= shut + push)) {
        offer(next, after, start, from, hop.paid + push_cost(start - close, op.track, hop.after), pushed);
        return;
      }
      after = next_user(there.track, after);
      if (after < 0) return;
    }
  };
  if (seen_.size() < spec.ops.size()) seen_.resize(spec.ops.size());
  for (std::size_t i = 0; i < spec.ops.size(); ++i) seen_[i].clear();
  hops_.clear();
  heap_.clear();
  std::vector<int>& hints = hint_[at(train)];
  const Operation& entry_op = spec.ops[0];
  offer(0, entry_op.track >= 0 ? locate(entry_op.track, entry_op.earliest, hints[0]) : kNone,
        entry_op.earliest, kNone, 0.0, kNone);
  const int exit = static_cast<int>(spec.ops.size()) - 1;
  while (!heap_.empty()) {
    std::pop_heap(heap_.begin(), heap_.end(), later);
    const Entry entry = heap_.back();
    heap_.pop_back();
    const Operation& op = spec.ops[at(entry.op)];
    if (entry.parent >= 0 && op.track >= 0 &&
        spec.ops[at(hops_[at(entry.parent)].op)].track != op.track) {
      const int behind = next_user(op.track, entry.after);
      if (behind >= 0) enter(entry.parent, entry.op, behind);
    }
    auto& seen = seen_[at(entry.op)];
    if (std::find(seen.begin(), seen.end(), entry.after) != seen.end()) continue;
    seen.push_back(entry.after);
    const int here = static_cast<int>(hops_.size());
    hops_.push_back({entry.op, entry.after, entry.start, entry.parent, entry.paid, entry.pushed});
    if (entry.op == exit) {
      put_route(train, hops_, here);
      return settle();
    }
    const int close = closes(op.track, entry.after);
    for (const int next : op.next) {
      const Operation& there = spec.ops[at(next)];
      const int ready = std::max(entry.start + op.duration, there.earliest);
      if (close < kFar && ready > close + push) continue;
      if (there.track >= 0 && there.track == op.track) {
        offer(next, entry.after, ready, here, entry.paid, entry.pushed);
      } else if (there.track < 0) {
        offer(next, kNone, ready, here, entry.paid + push_cost(ready - close, op.track, entry.after),
              ready > close ? next_user(op.track, entry.after) : entry.pushed);
      } else {
        enter(here, next, locate(there.track, ready, hints[at(next)]));
      }
    }
  }
  return false;
}

// One move at temperature `heat`; undone again when it is not accepted.
bool OrderSearch::step(const OrderSettings& settings, double heat, OrderStats& stats) {
  int before = kNone;
  int after = kNone;
  if (!pick(settings.cap, before, after, chain_)) return false;
  std::uniform_real_distribution<double> unit(0.0, 1.0);
  const std::size_t mark = log_.size();
  const long long old = score_;
  const double dice = unit(random_);
  const int kind = dice < settings.order_share ? 0
                   : dice < settings.order_share + settings.reroute_share ? 1 : 2;
  ++stats.moves[kind];
  const double limit = -heat * std::log(1.0 - unit(random_));
  // A move that is already far too expensive is dropped before all times are redone. Trains
  // still to be redone could win some of it back, hence the margin.
  give_up_ = old + static_cast<long long>(limit) + static_cast<long long>(settings.margin * typical_);
  bool valid = true;
  if (kind == 0) {
    valid = move_order(before, after);
  } else {
    const int pushes[3] = {0, settings.push / 4, settings.push};
    group_.assign(1, cell(at(after)).train);
    if (kind == 1) {
      if (random_() % 2 == 0) group_[0] = cell(at(before)).train;
    } else {
      group_.push_back(cell(at(before)).train);
      const std::size_t size = 2 + random_() % at(std::max(1, settings.group - 1));
      for (int tries = 0; group_.size() < size && tries < 8; ++tries) {
        const int extra = cell(at(chain_[random_() % chain_.size()])).train;
        if (std::find(group_.begin(), group_.end(), extra) == group_.end()) group_.push_back(extra);
      }
    }
    for (const int train : group_) take_out(train);
    if (!settings.lazy) valid = settle();
    for (std::size_t i = 0; valid && i < group_.size(); ++i) {
      valid = insert(group_[i], pushes[random_() % 3]);
    }
  }
  if (!valid) ++stats.blocked;
  if (!valid || static_cast<double>(score_ - old) > limit) {
    undo(mark);
    score_ = old;
    return false;
  }
  if (settings.self_check) check();
  ++stats.accepted[kind];
  if (score_ < old) ++stats.improved[kind];
  return true;
}

// An expensive order move, then a few moves on the trains it delayed. Kept or undone as one.
bool OrderSearch::kick(const OrderSettings& settings, double heat, OrderStats& stats) {
  int before = kNone;
  int after = kNone;
  if (!pick(settings.cap, before, after, chain_)) return false;
  ++stats.kicks;
  const long long old = score_;
  give_up_ = old + static_cast<long long>(settings.kick_cost * typical_);
  if (!move_order(before, after) || score_ > give_up_) {
    undo(0);
    score_ = old;
    return false;
  }
  for (const Undo& item : log_) {
    const int node = node_of(item.where);
    if (node < 0 || item.where != &cell(at(node)).time) continue;
    const int train = cell(at(node)).train;
    if (node == last(train) && cell(at(node)).time > item.old &&
        std::find(focus_.begin(), focus_.end(), train) == focus_.end()) {
      focus_.push_back(train);
    }
  }
  if (!focus_.empty()) {
    for (int i = 0; i < settings.kick_steps && score_ >= old; ++i) step(settings, heat, stats);
  }
  focus_.clear();
  if (static_cast<double>(score_ - old) > heat) {
    undo(0);
    score_ = old;
    return false;
  }
  if (score_ < old) ++stats.kicks_improved;
  return true;
}

void OrderSearch::run(const OrderSettings& settings, const Deadline& clock, double until,
                      OrderStats& stats) {
  const double begin = clock.seconds();
  std::uniform_real_distribution<double> unit(0.0, 1.0);
  long long unsorted = 0;
  while (true) {
    const double now = clock.seconds();
    if (now >= until || score_ == 0) return;
    const double done = (now - begin) / (until - begin);
    const double heat = typical_ * settings.hot * std::pow(settings.cold / settings.hot, done);
    const bool big = unit(random_) < settings.kick_share;
    if (!(big ? kick(settings, heat, stats) : step(settings, heat, stats))) continue;
    if (!copy_all_) {
      for (const Undo& item : log_) {
        const int node = node_of(item.where);
        if (node >= 0) changed_.push_back(node);
      }
    }
    log_.clear();
    keep_best();
    if (++unsorted >= kSortEvery) {
      sort_by_time();
      unsorted = 0;
    }
  }
}

// ---------------------------------------------------------------- result

std::vector<Plan> OrderSearch::best_plans() const {
  std::vector<Plan> plans(best_length_.size());
  for (std::size_t i = 0; i < plans.size(); ++i) {
    for (int k = 0; k < best_length_[i]; ++k) {
      const std::size_t node = at(base_[i] + k);
      plans[i].push_back({best_[node].op, best_[node].time});
    }
  }
  return plans;
}

std::vector<Event> OrderSearch::best_events() const {
  std::vector<std::pair<std::pair<int, int>, Event>> sorted;
  for (std::size_t i = 0; i < best_length_.size(); ++i) {
    for (int k = 0; k < best_length_[i]; ++k) {
      const std::size_t node = at(base_[i] + k);
      sorted.push_back({{best_[node].time, best_[node].rank},
                        {best_[node].time, static_cast<int>(i), best_[node].op}});
    }
  }
  std::sort(sorted.begin(), sorted.end(),
            [](const auto& a, const auto& b) { return a.first < b.first; });
  std::vector<Event> events;
  for (const auto& item : sorted) events.push_back(item.second);
  return events;
}
