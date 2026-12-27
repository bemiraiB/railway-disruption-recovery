// order_search.cpp: implementation of OrderSearch (see order_search.hpp).
#include "order_search.hpp"

#include <algorithm>
#include <cmath>
#include <numeric>
#include <stdexcept>
#include <string>

namespace {
constexpr int kNone = -1;
constexpr int kUnlinked = -2;
constexpr int kFar = std::numeric_limits<int>::max() / 4;
constexpr int kLongestChain = 400;
constexpr double kExitWeight = 0.05;  // an earlier exit counts a little for a train in time
constexpr long long kSortEvery = 300;
}  // namespace

template <typename Visit>
void OrderSearch::each_start(int node, Visit visit) const {
  const int holds = static_cast<int>(op_of(node).holds.size());
  for (int j = 0; j < holds; ++j) {
    const int s = slot_id(node, j);
    if (slot(s).use == s) visit(s);
  }
}

template <typename Visit>
void OrderSearch::each_end(int node, Visit visit) const {
  if (node == first(cell(node).train)) return;
  const int holds = static_cast<int>(op_of(node - 1).holds.size());
  for (int j = 0; j < holds; ++j) {
    const int use = slot(slot_id(node - 1, j)).use;
    if (use >= 0 && slot(use).end == node) visit(use);
  }
}

// ---------------------------------------------------------------- set-up

OrderSearch::OrderSearch(const Problem& problem, const std::vector<Plan>& plans, long long floor, Random& random)
    : problem_(problem), random_(random), floor_(floor) {
  int nodes = 0;
  std::size_t most_ops = 0;
  for (std::size_t i = 0; i < plans.size(); ++i) {
    const auto& ops = problem.trains[i].ops;
    most_ops = std::max(most_ops, ops.size());
    std::vector<int> steps(ops.size(), 1);  // the longest route decides how many nodes a train can need
    for (std::size_t k = ops.size(); k-- > 0;) {
      width_ = std::max(width_, static_cast<int>(ops[k].holds.size()));
      for (const int next : ops[k].next) steps[k] = std::max(steps[k], 1 + steps[at(next)]);
    }
    base_.push_back(nodes);
    room_.push_back(steps[0]);
    nodes += steps[0];
    cells_.resize(at(nodes));
    for (int node = base_.back(); node < nodes; ++node) cell(node).train = static_cast<int>(i);
  }
  slots_.resize(at(nodes) * at(width_));
  length_.assign(plans.size(), 0);
  node_at_.resize(at(nodes));
  head_.assign(at(problem.tracks), kNone);
  hint_.assign(at(problem.tracks), kNone);
  taken_.assign(at(problem.tracks), kNone);
  seen_.resize(most_ops);
  for (std::size_t i = 0; i < plans.size(); ++i) {
    const Occupancy empty(problem, 60, 1.0, false);
    const Plan alone = RouteSearch(problem, empty).find(static_cast<int>(i), true, 0);
    long long sum = 0;
    for (const Step& step : alone) sum += problem.trains[i].ops[at(step.op)].score(step.start);
    solo_score_.push_back(sum);
  }

  std::vector<std::vector<int>> uses(at(problem.tracks));
  for (std::size_t i = 0; i < plans.size(); ++i) {
    const Plan& plan = plans[i];
    const int train = static_cast<int>(i);
    length_[i] = static_cast<int>(plan.size());
    for (int k = 0; k < room_[i]; ++k) {
      const Step& step = plan[std::min(at(k), plan.size() - 1)];
      cell(base_[i] + k).op = step.op;
      cell(base_[i] + k).time = step.start;
    }
    for (int node = first(train); node <= last(train); ++node) {
      const auto& holds = op_of(node).holds;
      for (std::size_t j = 0; j < holds.size(); ++j) {
        const int s = slot_id(node, static_cast<int>(j));
        int use = s;
        if (node > first(train)) {
          const auto& earlier = op_of(node - 1).holds;
          for (std::size_t e = 0; e < earlier.size(); ++e) {
            if (earlier[e].track == holds[j].track) use = slot(slot_id(node - 1, static_cast<int>(e))).use;
          }
        }
        slot(s).use = use;
        slot(use).end = node == last(train) ? kEndless : node + 1;
        if (use == s) uses[at(holds[j].track)].push_back(s);
      }
    }
    score_ += train_score(train);
  }
  const auto end_time = [&](int use) { return slot(use).end == kEndless ? kFar : cell(slot(use).end).time; };
  for (std::size_t t = 0; t < uses.size(); ++t) {
    auto& list = uses[t];
    std::sort(list.begin(), list.end(), [&](int a, int b) {
      return std::pair(cell(start_of(a)).time, end_time(a)) < std::pair(cell(start_of(b)).time, end_time(b));
    });
    int previous = kNone;
    for (const int use : list) {
      slot(use).before = previous;
      slot(use).behind = kNone;
      (previous < 0 ? head_[t] : slot(previous).behind) = use;
      previous = use;
    }
  }
  std::iota(node_at_.begin(), node_at_.end(), 0);
  std::stable_sort(node_at_.begin(), node_at_.end(), [&](int a, int b) { return cell(a).time < cell(b).time; });
  for (int r = 0; r < nodes; ++r) cell(node_at_[at(r)]).rank = r;

  low_ = 0;  // exact hand-overs: some start times drop by a few seconds
  high_ = nodes - 1;
  touched_ = node_at_;
  if (!settle()) throw std::runtime_error("OrderSearch: the first timetable has a clash");
  log_.clear();
  best_score_ = std::numeric_limits<long long>::max();
  keep_best();
}

// ---------------------------------------------------------------- graph

long long OrderSearch::train_score(int train) const {
  long long sum = 0;
  for (int node = first(train); node <= last(train); ++node) sum += op_of(node).score(cell(node).time);
  return sum;
}

// Every step of the use closes the track for its own release time after it has ended.
int OrderSearch::free_from(int use, int* by) const {
  const int end = slot(use).end;
  if (end == kEndless) return kFar;
  const int wanted = track(use);
  int free = 0;
  for (int node = start_of(use); node < end; ++node) {
    for (const Hold& hold : op_of(node).holds) {
      if (hold.track != wanted) continue;
      if (cell(node + 1).time + hold.release >= free) {
        free = cell(node + 1).time + hold.release;
        if (by != nullptr) *by = node + 1;
      }
      break;
    }
  }
  return free;
}

int OrderSearch::earliest(int node) const {
  int start = op_of(node).earliest;
  const int train = cell(node).train;
  if (node != first(train)) start = std::max(start, cell(node - 1).time + op_of(node - 1).duration);
  each_start(node, [&](int use) {
    const int other = slot(use).before;
    if (other >= 0 && train_of(other) != train) start = std::max(start, free_from(other));
  });
  return start;
}

// The arc from -> to must agree with the topological order; the part between is redone.
void OrderSearch::need(int from, int to) {
  if (from < 0) {
    broken_ = true;
    return;
  }
  const int a = cell(from).rank;
  const int b = cell(to).rank;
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
  const int behind = before >= 0 ? slot(before).behind : head_[at(track)];
  set(slot(use).before, before);
  set(slot(use).behind, behind);
  if (before >= 0) {
    set(slot(before).behind, use);
    if (train_of(before) != train_of(use)) need(slot(before).end, start_of(use));
  } else {
    set(head_[at(track)], use);
  }
  touched_.push_back(start_of(use));
  if (behind >= 0) {
    set(slot(behind).before, use);
    if (train_of(behind) != train_of(use)) need(slot(use).end, start_of(behind));
    touched_.push_back(start_of(behind));
  }
}

void OrderSearch::unlink(int use) {
  const int before = slot(use).before;
  const int behind = slot(use).behind;
  if (before >= 0) set(slot(before).behind, behind);
  else set(head_[at(track(use))], behind);
  if (behind >= 0) {
    set(slot(behind).before, before);
    touched_.push_back(start_of(behind));
    if (before >= 0 && train_of(before) != train_of(behind)) need(slot(before).end, start_of(behind));
  }
  set(slot(use).before, kUnlinked);
  set(slot(use).behind, kUnlinked);
}

void OrderSearch::take_out(int train) {
  score_ -= train_score(train);
  for (int node = first(train); node <= last(train); ++node) {
    each_start(node, [&](int use) { unlink(use); });
  }
  for (int node = first(train); node <= last(train); ++node) {
    const int holds = static_cast<int>(op_of(node).holds.size());
    for (int j = 0; j < holds; ++j) {
      set(slot(slot_id(node, j)).use, kNone);
      set(slot(slot_id(node, j)).end, kNone);
    }
  }
  set(length_[at(train)], 0);
}

void OrderSearch::put_route(int train, int end) {
  int steps = 0;
  for (int i = end; i >= 0; i = hops_[at(i)].parent) ++steps;
  set(length_[at(train)], steps);
  std::vector<int>& follow = pending_;  // the hop of each step
  follow.assign(at(steps), kNone);
  int node = last(train);
  for (int i = end; i >= 0; i = hops_[at(i)].parent, --node) {
    set(cell(node).op, hops_[at(i)].op);
    set(cell(node).time, hops_[at(i)].start);
    follow[at(node - first(train))] = i;
  }
  for (node = first(train); node <= last(train); ++node) {
    touched_.push_back(node);
    if (node < last(train)) need(node, node + 1);
    const auto& holds = op_of(node).holds;
    for (std::size_t j = 0; j < holds.size(); ++j) {
      const int s = slot_id(node, static_cast<int>(j));
      int use = s;
      if (node > first(train)) {
        const auto& earlier = op_of(node - 1).holds;
        for (std::size_t e = 0; e < earlier.size(); ++e) {
          if (earlier[e].track == holds[j].track) use = slot(slot_id(node - 1, static_cast<int>(e))).use;
        }
      }
      set(slot(s).use, use);
      set(slot(use).end, node == last(train) ? kEndless : node + 1);
    }
  }
  for (node = first(train); node <= last(train); ++node) {
    const Hop& hop = hops_[at(follow[at(node - first(train))])];
    each_start(node, [&](int use) {
      const int here = track(use);
      int before = gaps_[at(hop.gaps + use % width_)];
      // Behind an earlier use of the same train in the same gap.
      while (true) {
        const int next = next_user(here, before);
        if (next < 0 || train_of(next) != train) break;
        before = next;
      }
      link_after(use, here, before);
    });
  }
  score_ += train_score(train);
}

bool OrderSearch::reorder() {
  if (high_ < low_) return true;
  const int low = low_;
  const int high = high_;
  low_ = 0;
  high_ = -1;
  const auto inside = [&](int node) { return cell(node).rank >= low && cell(node).rank <= high; };
  window_.assign(node_at_.begin() + low, node_at_.begin() + high + 1);
  queue_.clear();
  for (const int node : window_) {
    int count = 0;
    if (in_route(node)) {
      if (node != first(cell(node).train) && inside(node - 1)) ++count;
      each_start(node, [&](int use) {
        const int other = slot(use).before;
        if (other >= 0 && train_of(other) != cell(node).train && inside(slot(other).end)) ++count;
      });
    }
    cell(node).degree = count;
    if (count == 0) queue_.push_back(node);
  }
  for (std::size_t k = 0; k < queue_.size(); ++k) {
    const int node = queue_[k];
    if (!in_route(node)) continue;
    const auto release = [&](int next) {
      if (inside(next) && --cell(next).degree == 0) queue_.push_back(next);
    };
    if (node != last(cell(node).train)) release(node + 1);
    each_end(node, [&](int use) {
      const int next = slot(use).behind;
      if (next >= 0 && train_of(next) != cell(node).train) release(start_of(next));
    });
  }
  if (queue_.size() != window_.size()) return false;
  for (std::size_t k = 0; k < queue_.size(); ++k) {
    const int rank = low + static_cast<int>(k);
    set(node_at_[at(rank)], queue_[k]);
    set(cell(queue_[k]).rank, rank);
  }
  return true;
}

void OrderSearch::push_ready(int node) {
  if (cell(node).queued || !in_route(node)) return;
  cell(node).queued = 1;
  queue_.push_back(node);
  std::push_heap(queue_.begin(), queue_.end(), [&](int a, int b) { return cell(a).rank > cell(b).rank; });
}

bool OrderSearch::settle() {
  if (broken_ || !reorder()) {
    touched_.clear();
    return false;
  }
  queue_.clear();
  for (const int node : touched_) push_ready(node);
  touched_.clear();
  bool valid = true;
  while (!queue_.empty()) {
    std::pop_heap(queue_.begin(), queue_.end(), [&](int a, int b) { return cell(a).rank > cell(b).rank; });
    const int node = queue_.back();
    queue_.pop_back();
    cell(node).queued = 0;
    if (!valid) continue;
    const int start = earliest(node);
    const int train = cell(node).train;
    if (start >= kFar || (node == first(train) && start > op_of(node).earliest)) {
      valid = false;
      continue;
    }
    if (start != cell(node).time) {
      const Operation& op = op_of(node);
      score_ += op.score(start) - op.score(cell(node).time);
      if (score_ > give_up_) valid = false;
      set(cell(node).time, start);
      if (node != last(train)) push_ready(node + 1);
      if (node == first(train)) continue;
      // Also uses that go on: an earlier step of theirs can close the track for longest.
      const int holds = static_cast<int>(op_of(node - 1).holds.size());
      for (int j = 0; j < holds; ++j) {
        const int next = slot(slot(slot_id(node - 1, j)).use).behind;
        if (next >= 0 && train_of(next) != train) push_ready(start_of(next));
      }
    }
  }
  return valid;
}

void OrderSearch::undo(std::size_t mark) {
  while (log_.size() > mark) {
    *log_.back().where = log_.back().old;
    log_.pop_back();
  }
  touched_.clear();
  broken_ = false;
  low_ = 0;
  high_ = -1;
}

// Moves let the topological order drift away from the clock. Time order is also a valid one.
void OrderSearch::sort_by_time() {
  std::vector<int>& old = window_;
  old.resize(cells_.size());
  for (std::size_t n = 0; n < cells_.size(); ++n) old[n] = cells_[n].rank;
  std::sort(node_at_.begin(), node_at_.end(), [&](int a, int b) {
    return std::pair(cell(a).time, old[at(a)]) < std::pair(cell(b).time, old[at(b)]);
  });
  for (std::size_t r = 0; r < node_at_.size(); ++r) cell(node_at_[r]).rank = static_cast<int>(r);
}

void OrderSearch::keep_best() {
  if (score_ >= best_score_) return;
  best_score_ = score_;
  best_ = cells_;
  best_length_ = length_;
}

void OrderSearch::check() const {  // recalculates everything from the routes and the orders alone
  const auto fail = [](const char* what) { throw std::logic_error(std::string("OrderSearch self-check: ") + what); };
  long long sum = 0;
  for (std::size_t i = 0; i < length_.size(); ++i) sum += train_score(static_cast<int>(i));
  if (sum != score_) fail("score");
  int seen = 0;
  for (std::size_t t = 0; t < head_.size(); ++t) {
    int previous = kNone;
    for (int use = head_[t]; use >= 0; use = slot(use).behind) {
      ++seen;
      if (track(use) != static_cast<int>(t) || slot(use).use != use) fail("track of a use");
      if (slot(use).before != previous) fail("links");
      if (previous >= 0 && train_of(previous) != train_of(use)) {
        if (slot(previous).end < 0 || cell(slot(previous).end).rank >= cell(start_of(use)).rank) fail("order");
        if (free_from(previous) > cell(start_of(use)).time) fail("clash");
      }
      previous = use;
    }
  }
  for (std::size_t n = 0; n < cells_.size(); ++n) {
    const int node = static_cast<int>(n);
    if (node_at_[at(cell(node).rank)] != node) fail("rank");
    if (!in_route(node)) continue;
    each_start(node, [&](int) { --seen; });
    if (earliest(node) != cell(node).time) fail("time");
    if (node == last(cell(node).train)) continue;
    if (cell(node).rank >= cell(node + 1).rank) fail("route order");
    const auto& next = op_of(node).next;
    if (std::find(next.begin(), next.end(), cell(node + 1).op) == next.end()) fail("route");
  }
  if (seen != 0) fail("a use is missing on its track");
}

// ---------------------------------------------------------------- moves

// Follows what holds a late train up, from its last late step backwards. `chain` gets the uses that
// had to wait for the use before them; one of these hand-overs is chosen.
bool OrderSearch::pick(int cap, int& before, int& after, std::vector<int>& chain) {
  long long total = 0;
  const auto trains = focus_.empty() ? length_.size() : focus_.size();
  const auto candidate = [&](std::size_t k) { return focus_.empty() ? static_cast<int>(k) : focus_[k]; };
  std::vector<long long>& excess = excess_;
  excess.resize(trains);
  for (std::size_t k = 0; k < trains; ++k) {
    const int train = candidate(k);
    excess[k] = std::clamp<long long>(train_score(train) - solo_score_[at(train)], 0, cap);
    total += excess[k];
  }
  if (total == 0) return false;
  long long ticket = static_cast<long long>(random_() % static_cast<std::uint64_t>(total));
  std::size_t chosen = 0;
  while (ticket >= excess[chosen]) ticket -= excess[chosen++];
  const int train = candidate(chosen);
  alone_ = kNone;
  int node = last(train);
  if (problem_.trains[at(train)].scored_on_the_way) {  // one of the late steps
    int late = 0;
    for (int n = first(train); n <= last(train); ++n) {
      const Operation& op = op_of(n);
      if (op.coeff > 0 && cell(n).time > op.threshold && random_() % at(++late) == 0) node = n;
    }
  }
  chain.clear();
  for (int steps = 0; steps < 20 * kLongestChain && chain.size() < at(kLongestChain); ++steps) {
    const int start = cell(node).time;
    const bool is_first = node == first(cell(node).train);
    const bool own = !is_first && cell(node - 1).time + op_of(node - 1).duration == start;
    int go = kNone;
    int found = 0;
    each_start(node, [&](int use) {
      const int other = slot(use).before;
      if (other < 0 || train_of(other) == cell(node).train) return;
      int by = kNone;
      if (free_from(other, &by) != start) return;
      chain.push_back(use);
      if (random_() % at(++found) == 0) go = by;
    });
    if (found > 0 && (!own || random_() % 2 == 0)) node = go;
    else if (own) node = node - 1;
    else break;
  }
  if (chain.empty()) {  // no train is in its way: a fixed cost of its route, which another route may avoid
    if (problem_.trains[at(train)].scored_on_the_way) alone_ = train;
    return false;
  }
  after = chain[random_() % chain.size()];
  before = slot(after).before;
  while (random_() % 4 == 0) {  // sometimes past more than one train
    const int further = slot(before).before;
    if (further < 0 || train_of(further) == train_of(after)) break;
    before = further;
  }
  return true;
}

// Use `use` of the moved train has to pass `other`: remember the furthest one.
void OrderSearch::aim(int use, int other, bool ahead) {
  int& now = slot(use).target;
  if (now >= 0) {
    const int a = cell(start_of(now)).rank;
    const int b = cell(start_of(other)).rank;
    if (ahead ? a <= b : a >= b) return;
  }
  now = other;
  pending_.push_back(use);
}

// Closure of "use goes before (ahead) or after `other`": every hand-over that would close a
// circle with it is turned as well.
void OrderSearch::force(int use, int other, bool ahead) {
  const int train = train_of(use);
  pending_.clear();
  aim(use, other, ahead);
  std::vector<int>& stack = queue_;
  for (std::size_t k = 0; k < pending_.size(); ++k) {
    const int mine = pending_[k];
    const int limit = ahead ? slot(mine).end : start_of(mine);
    if (limit < 0) {
      broken_ = true;
      break;
    }
    const int bound = cell(limit).rank;
    const auto visit = [&](int node) {
      if (node < 0 || cell(node).train == train) return;
      if (ahead ? cell(node).rank > bound : cell(node).rank < bound) return;
      int& mark = cell(node).mark;
      if (mark >= 0 && (ahead ? mark >= limit : mark <= limit)) return;
      if (mark < 0) marked_.push_back(node);
      mark = limit;
      stack.push_back(node);
    };
    const auto next_other = [&](int Slot::* link, int from) {
      int found = slot(from).*link;
      while (found >= 0 && train_of(found) == train) found = slot(found).*link;
      return found >= 0 && train_of(found) != train_of(from) ? found : kNone;
    };
    stack.clear();
    visit(ahead ? start_of(slot(mine).target) : slot(slot(mine).target).end);
    while (!stack.empty()) {
      const int node = stack.back();
      stack.pop_back();
      const auto pass = [&](int passed) {
        // The uses of the moved train on this track that are on the wrong side now.
        const int rank = cell(start_of(passed)).rank;
        for (int u = taken_[at(track(passed))]; u >= 0; u = slot(u).link) {
          const bool wrong = ahead ? start_of(u) <= limit && cell(start_of(u)).rank > rank
                                   : (slot(u).end < 0 || slot(u).end >= limit) && cell(start_of(u)).rank < rank;
          if (wrong) aim(u, passed, ahead);
        }
        const int next = next_other(ahead ? &Slot::behind : &Slot::before, passed);
        if (next >= 0) visit(ahead ? start_of(next) : slot(next).end);
      };
      if (ahead) {
        if (node != last(cell(node).train)) visit(node + 1);
        each_end(node, pass);
      } else {
        if (node != first(cell(node).train)) visit(node - 1);
        each_start(node, pass);
      }
    }
  }
  for (const int node : marked_) cell(node).mark = kNone;
  marked_.clear();
}

bool OrderSearch::move_order(int before, int after) {
  const bool ahead = random_() % 2 == 0;
  const int use = ahead ? after : before;
  const int other = ahead ? before : after;
  const int train = train_of(use);
  for (int node = first(train); node <= last(train); ++node) {
    each_start(node, [&](int u) {
      int& list = taken_[at(track(u))];
      slot(u).link = list;
      list = u;
    });
  }
  force(use, other, ahead);
  std::vector<int> moved;
  for (int node = first(train); node <= last(train); ++node) {
    each_start(node, [&](int u) {
      taken_[at(track(u))] = kNone;
      if (slot(u).target >= 0) moved.push_back(u);
    });
  }
  for (const int u : moved) unlink(u);
  if (!ahead) std::reverse(moved.begin(), moved.end());
  for (const int u : moved) {
    const int neighbour = slot(u).target;
    slot(u).target = kNone;
    link_after(u, track(u), ahead ? slot(neighbour).before : neighbour);
  }
  return settle();
}

// The last use of a track that is over (and the track open again) at `time`, or -1.
int OrderSearch::locate(int track, int time) {
  int& hint = hint_[at(track)];
  const auto over = [&](int use) { return free_from(use) <= time; };
  int use = hint;
  if (use < 0 || !in_route(start_of(use)) || use % width_ >= static_cast<int>(op_of(start_of(use)).holds.size()) ||
      slot(use).use != use || slot(use).before == kUnlinked || this->track(use) != track) {
    use = head_[at(track)];
  }
  if (use < 0) return kNone;
  if (over(use)) {
    while (slot(use).behind >= 0 && over(slot(use).behind)) use = slot(use).behind;
  } else {
    while (use >= 0 && !over(use)) use = slot(use).before;
  }
  if (use >= 0) hint = use;
  return use;
}

// Puts a train that was taken out back on its cheapest route through the gaps between the
// other trains. It may stay up to `push` seconds into the next train's time.
bool OrderSearch::insert(int train, int push) {
  const Train& spec = problem_.trains[at(train)];
  const int exit = static_cast<int>(spec.ops.size()) - 1;
  const auto later = [](const Entry& a, const Entry& b) { return a.f > b.f; };
  const auto offer = [&](int op, int start, int parent, int gaps, double paid, int pushed) {
    const Operation& there = spec.ops[at(op)];
    paid += static_cast<double>(there.score(start));
    const int out = std::max(start + there.to_go, there.exit_floor);
    const Operation& end = spec.ops[at(exit)];
    const double rest = spec.scored_on_the_way ? static_cast<double>(there.least_later / kScorePoint)
                        : op == exit ? 0.0 : static_cast<double>(end.score(out));
    heap_.push_back({paid + rest + kExitWeight * out, start, op, parent, gaps, paid, pushed});
    std::push_heap(heap_.begin(), heap_.end(), later);
  };
  // Second at which the train has to be out of the way of the next one on a track it holds.
  const auto closes = [&](const Hold& hold, int after) {
    const int next = next_user(hold.track, after);
    return next >= 0 ? cell(start_of(next)).time - hold.release : kFar;
  };
  // Offers the first moment from `from_time` on at which the train can go on from hop `from` to `next`.
  const auto enter = [&](int from, int next, int from_time) {
    const Hop hop = from >= 0 ? hops_[at(from)] : Hop{0, 0, kNone, 0, 0.0, kNone};
    const Operation& there = spec.ops[at(next)];
    int start = from_time;
    int leave_by = kFar;
    int close = kFar;
    int in_the_way = hop.pushed;
    if (from >= 0) {
      const auto& holds = spec.ops[at(hop.op)].holds;
      for (std::size_t j = 0; j < holds.size(); ++j) {
        const int after = gaps_[at(hop.gaps) + j];
        const int c = closes(holds[j], after);
        if (c < close) {
          close = c;
          in_the_way = next_user(holds[j].track, after);
        }
      }
      if (close < kFar) leave_by = close + push;
    }
    const int gaps = static_cast<int>(gaps_.size());
    gaps_.resize(at(gaps) + there.holds.size());
    while (true) {
      if (start > leave_by || start >= kFar) break;
      const int pushed = start > close ? in_the_way : hop.pushed;
      int retry = kNone;
      for (std::size_t j = 0; j < there.holds.size() && retry < 0; ++j) {
        const Hold& hold = there.holds[j];
        int after = kUnlinked;
        if (from >= 0) {  // a track that it holds already
          const auto& holds = spec.ops[at(hop.op)].holds;
          for (std::size_t e = 0; e < holds.size(); ++e) {
            if (holds[e].track == hold.track) after = gaps_[at(hop.gaps) + e];
          }
        }
        const bool held = after != kUnlinked;
        if (!held) after = locate(hold.track, start);
        gaps_[at(gaps) + j] = after;
        const int following = next_user(hold.track, after);
        if (following < 0) continue;
        const int shut = cell(start_of(following)).time - hold.release;
        // Ahead of a pushed train here and behind it further on would be a deadlock.
        const bool circle = !held && pushed >= 0 && after >= 0 && train_of(after) == train_of(pushed) &&
                            start_of(after) >= start_of(pushed);
        if (next == exit || circle || start + there.duration > shut + push) {
          if (held) retry = kFar;
          else retry = std::max(start + 1, free_from(following));
        }
      }
      if (retry < 0) {
        const double cost = start > close ? static_cast<double>(start - close) : 0.0;
        offer(next, start, from, gaps, hop.paid + cost, pushed);
        return;
      }
      start = retry;
    }
    gaps_.resize(at(gaps));
  };
  for (std::size_t i = 0; i < spec.ops.size(); ++i) seen_[i].clear();
  hops_.clear();
  heap_.clear();
  gaps_.clear();
  enter(kNone, 0, spec.ops[0].earliest);
  if (heap_.empty() || heap_.front().start != spec.ops[0].earliest) return false;
  while (!heap_.empty()) {
    std::pop_heap(heap_.begin(), heap_.end(), later);
    const Entry entry = heap_.back();
    heap_.pop_back();
    const Operation& op = spec.ops[at(entry.op)];
    const int holds = static_cast<int>(op.holds.size());
    if (entry.parent >= 0) {  // the next gap on one of the tracks it enters
      int again = kFar;
      const Hop& from = hops_[at(entry.parent)];
      for (int j = 0; j < holds; ++j) {
        const auto& before = spec.ops[at(from.op)].holds;
        const int wanted = op.holds[at(j)].track;
        if (std::any_of(before.begin(), before.end(), [&](const Hold& h) { return h.track == wanted; })) continue;
        const int following = next_user(wanted, gaps_[at(entry.gaps + j)]);
        if (following >= 0) again = std::min(again, free_from(following));
      }
      if (again < kFar) enter(entry.parent, entry.op, std::max(again, entry.start + 1));
    }
    auto& seen = seen_[at(entry.op)];
    const bool known = std::any_of(seen.begin(), seen.end(), [&](int gaps) {
      return std::equal(gaps_.begin() + gaps, gaps_.begin() + gaps + holds, gaps_.begin() + entry.gaps);
    });
    if (known) continue;
    seen.push_back(entry.gaps);
    const int here = static_cast<int>(hops_.size());
    hops_.push_back({entry.op, entry.start, entry.parent, entry.gaps, entry.paid, entry.pushed});
    if (entry.op == exit) {
      put_route(train, here);
      return settle();
    }
    for (const int next : op.next) {
      enter(here, next, std::max(entry.start + op.duration, spec.ops[at(next)].earliest));
    }
  }
  return false;
}

// One move at temperature `heat`; undone again when it is not accepted.
bool OrderSearch::step(const OrderSettings& settings, double heat, OrderStats& stats) {
  int before = kNone;
  int after = kNone;
  const bool found = pick(settings.cap, before, after, chain_);
  if (!found && alone_ < 0) return false;
  std::uniform_real_distribution<double> unit(0.0, 1.0);
  const std::size_t mark = log_.size();
  const long long old = score_;
  const double dice = unit(random_);
  const int kind = !found ? 1 : dice < settings.order_share ? 0 : dice < settings.order_share + settings.reroute_share ? 1 : 2;
  ++stats.moves[kind];
  const double limit = -heat * std::log(1.0 - unit(random_));
  give_up_ = old + static_cast<long long>(limit) + settings.margin;
  bool valid = true;
  if (kind == 0) {
    valid = move_order(before, after);
  } else {
    const int pushes[3] = {0, settings.push / 4, settings.push};
    group_.assign(1, found ? train_of(after) : alone_);
    if (!found) {
      // only this train
    } else if (kind == 1) {
      if (random_() % 2 == 0) group_[0] = train_of(before);
    } else {
      group_.push_back(train_of(before));
      const std::size_t size = 2 + random_() % at(std::max(1, settings.group - 1));
      for (int tries = 0; group_.size() < size && tries < 8; ++tries) {
        const int extra = train_of(chain_[random_() % chain_.size()]);
        if (std::find(group_.begin(), group_.end(), extra) == group_.end()) group_.push_back(extra);
      }
    }
    for (const int train : group_) take_out(train);
    for (std::size_t i = 0; valid && i < group_.size(); ++i) valid = insert(group_[i], pushes[random_() % 3]);
  }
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
  if (!pick(settings.cap, before, after, chain_)) return alone_ >= 0 && step(settings, heat, stats);
  ++stats.kicks;
  const long long old = score_;
  give_up_ = old + settings.kick_cost;
  if (!move_order(before, after) || score_ > give_up_) {
    undo(0);
    score_ = old;
    return false;
  }
  const auto from = reinterpret_cast<std::uintptr_t>(cells_.data());
  for (const Undo& item : log_) {
    const std::size_t node = (reinterpret_cast<std::uintptr_t>(item.where) - from) / sizeof(Cell);
    if (node >= cells_.size() || item.where != &cells_[node].time || cells_[node].time <= item.old) continue;
    const int train = cells_[node].train;
    if (!in_route(static_cast<int>(node)) || op_of(static_cast<int>(node)).coeff == 0) continue;
    if (std::find(focus_.begin(), focus_.end(), train) == focus_.end()) focus_.push_back(train);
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

void OrderSearch::run(const OrderSettings& settings, const Deadline& clock, double until, OrderStats& stats) {
  const double begin = clock.seconds();
  std::uniform_real_distribution<double> unit(0.0, 1.0);
  long long unsorted = 0;
  while (true) {
    const double now = clock.seconds();
    if (now >= until || score_ <= floor_) return;
    const double done = (now - begin) / (until - begin);
    const double heat = settings.hot * std::pow(settings.cold / settings.hot, done);
    const bool big = unit(random_) < settings.kick_share;
    if (!(big ? kick(settings, heat, stats) : step(settings, heat, stats))) continue;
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
    for (int k = 0; k < best_length_[i]; ++k) plans[i].push_back({best_[at(base_[i] + k)].op, best_[at(base_[i] + k)].time});
  }
  return plans;
}

std::vector<Event> OrderSearch::best_events() const {
  std::vector<std::pair<std::pair<int, int>, Event>> sorted;
  for (std::size_t i = 0; i < best_length_.size(); ++i) {
    for (int k = 0; k < best_length_[i]; ++k) {
      const Cell& node = best_[at(base_[i] + k)];
      sorted.push_back({{node.time, node.rank}, {node.time, static_cast<int>(i), node.op}});
    }
  }
  std::sort(sorted.begin(), sorted.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
  std::vector<Event> events;
  for (const auto& item : sorted) events.push_back(item.second);
  return events;
}
