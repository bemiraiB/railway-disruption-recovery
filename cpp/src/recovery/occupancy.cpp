// occupancy.cpp
//
// Purpose:
//   Implement the index of trains by cell and time.
//
// Inputs:
//   Paths with their train index.
//
// Outputs:
//   The trains a path or a single step runs into.
//
// Example:
//   std::vector<int> met = occupancy.clashes(path, train);

#include "rail_recovery/recovery/occupancy.hpp"

#include <algorithm>
#include <stdexcept>

#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

Occupancy::Occupancy(int num_cells, int first_time)
    : first_time_(first_time), cells_(static_cast<std::size_t>(num_cells)) {}

void Occupancy::insert(int train, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int cell = state_cell(path.states[k]);
    const int time = path.start_time + static_cast<int>(k);
    std::vector<int>& line = cells_[static_cast<std::size_t>(cell)];
    const std::size_t t = static_cast<std::size_t>(time - first_time_);
    if (t >= line.size()) line.resize(t + 1, kNobody);
    if (line[t] == kNobody) {
      line[t] = train;
    } else {
      others_[key(cell, time)].push_back(train);
    }
  }
}

void Occupancy::erase(int train, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int cell = state_cell(path.states[k]);
    const int time = path.start_time + static_cast<int>(k);
    int& first = cells_[static_cast<std::size_t>(cell)][static_cast<std::size_t>(time - first_time_)];
    const auto more = others_.find(key(cell, time));
    if (more == others_.end()) {
      if (first != train) throw std::logic_error("Occupancy: erasing a path that is not there");
      first = kNobody;
      continue;
    }
    std::vector<int>& rest = more->second;
    if (first == train) {
      first = rest.back();
      rest.pop_back();
    } else {
      const auto it = std::find(rest.begin(), rest.end(), train);
      if (it == rest.end()) throw std::logic_error("Occupancy: erasing a path that is not there");
      rest.erase(it);
    }
    if (rest.empty()) others_.erase(more);
  }
}

void Occupancy::trains_on(int cell, int time, std::vector<int>& out) const {
  const std::vector<int>& line = cells_[static_cast<std::size_t>(cell)];
  if (time < first_time_) return;
  const std::size_t t = static_cast<std::size_t>(time - first_time_);
  if (t >= line.size() || line[t] == kNobody) return;
  out.push_back(line[t]);
  if (others_.empty()) return;
  const auto more = others_.find(key(cell, time));
  if (more != others_.end()) out.insert(out.end(), more->second.begin(), more->second.end());
}

void Occupancy::step_clashes(int from, int to, int time, int train, std::vector<int>& out) const {
  std::vector<int> here;
  trains_on(to, time, here);
  for (const int other : here) {
    if (other != train) out.push_back(other);
  }
  if (from < 0 || from == to) return;
  // A swap: somebody was on `to` one step earlier and is on `from` now.
  std::vector<int> before;
  std::vector<int> after;
  trains_on(to, time - 1, before);
  if (before.empty()) return;
  trains_on(from, time, after);
  for (const int other : before) {
    if (other != train && std::find(after.begin(), after.end(), other) != after.end()) {
      out.push_back(other);
    }
  }
}

std::vector<int> Occupancy::clashes(const Path& path, int train) const {
  std::vector<int> found;
  int from = -1;
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int cell = state_cell(path.states[k]);
    step_clashes(from, cell, path.start_time + static_cast<int>(k), train, found);
    from = cell;
  }
  std::sort(found.begin(), found.end());
  found.erase(std::unique(found.begin(), found.end()), found.end());
  return found;
}

}  // namespace rail_recovery
