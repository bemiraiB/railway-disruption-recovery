// reservation_table.cpp
//
// Purpose:
//   Implement the space-time reservation table: add and remove train paths and answer vertex,
//   swap and (in stay-at-target mode) target conflict queries.
//
// Inputs:
//   Train indices and their Paths.
//
// Outputs:
//   Occupancy answers for the single-train search and the neighbourhood rules.
//
// Example:
//   ReservationTable table(num_cells);
//   table.add_path(0, path);
//   bool free = table.is_cell_free(cell, time, /*agent=*/1);

#include "rail_recovery/reservation_table.hpp"

#include <stdexcept>

#include "rail_recovery/pricing/price_table.hpp"
#include "rail_recovery/rail_graph.hpp"

namespace rail_recovery {

ReservationTable::ReservationTable(int num_cells, bool stay_at_target)
    : cells_(static_cast<std::size_t>(num_cells > 0 ? num_cells : 0)),
      goal_time_(cells_.size(), kNever),
      goal_agent_(cells_.size(), kNoAgent),
      stay_at_target_(stay_at_target) {}

void ReservationTable::add_path(int agent, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    std::vector<int>& slots = cells_[state_cell(path.states[k])];
    if (static_cast<int>(slots.size()) <= time) slots.resize(time + 1, kNoAgent);
    int& slot = slots[time];
    if (slot != kNoAgent && slot != agent) {
      throw std::logic_error("ReservationTable: vertex conflict while adding a path");
    }
    slot = agent;
  }
  if (path.empty()) return;
  if (mirror_ != nullptr) mirror_->insert(path);
  ++arrivals_[path.arrival_time()];
  if (stay_at_target_) {
    const int goal = state_cell(path.states.back());
    goal_time_[goal] = path.arrival_time();
    goal_agent_[goal] = agent;
  }
}

void ReservationTable::remove_path(int agent, const Path& path) {
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const int time = path.start_time + static_cast<int>(k);
    std::vector<int>& slots = cells_[state_cell(path.states[k])];
    if (time < static_cast<int>(slots.size()) && slots[time] == agent) slots[time] = kNoAgent;
  }
  if (path.empty()) return;
  if (mirror_ != nullptr) mirror_->erase(path);
  const auto it = arrivals_.find(path.arrival_time());
  if (it != arrivals_.end() && --it->second == 0) arrivals_.erase(it);
  if (stay_at_target_) {
    const int goal = state_cell(path.states.back());
    if (goal_agent_[goal] == agent) {
      goal_time_[goal] = kNever;
      goal_agent_[goal] = kNoAgent;
    }
  }
}

int ReservationTable::path_occupant(int cell, int time) const {
  const std::vector<int>& slots = cells_[cell];
  if (time < 0 || time >= static_cast<int>(slots.size())) return kNoAgent;
  return slots[time];
}

int ReservationTable::occupant(int cell, int time) const {
  const int moving = path_occupant(cell, time);
  if (moving != kNoAgent) return moving;
  if (stay_at_target_ && goal_time_[cell] <= time) return goal_agent_[cell];
  return kNoAgent;
}

int ReservationTable::last_path_time(int cell) const {
  const std::vector<int>& slots = cells_[cell];
  for (int t = static_cast<int>(slots.size()) - 1; t >= 0; --t) {
    if (slots[t] != kNoAgent) return t;
  }
  return -1;
}

bool ReservationTable::is_cell_free(int cell, int time, int agent) const {
  const int other = occupant(cell, time);
  return other < 0 || other == agent;
}

bool ReservationTable::is_move_free(int from_cell, int to_cell, int time, int agent) const {
  if (!is_cell_free(to_cell, time + 1, agent)) return false;
  // Swap: the train now in to_cell would be in from_cell one step later.
  const int other = occupant(to_cell, time);
  return other < 0 || other == agent || occupant(from_cell, time + 1) != other;
}

}  // namespace rail_recovery
