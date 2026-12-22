// section_prices.cpp
//
// Purpose:
//   Implement prices for head-on meetings in single-track sections.
//
// Inputs:
//   Paths, moves and clashes of trains.
//
// Outputs:
//   Meeting costs and raised section prices.
//
// Example:
//   const int section = prices.meeting_section(a, b, time);
//   if (section >= 0) prices.raise(section, a, b, kCostUnit);

#include "rail_recovery/pricing/section_prices.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <utility>

namespace rail_recovery {

SectionPrices::SectionPrices(const RailGraph& graph, const std::vector<PricedTrain>& trains,
                             Cost base_price, double hard_threshold)
    : sections_(graph),
      base_(base_price),
      threshold_(static_cast<Cost>(std::llround(hard_threshold * static_cast<double>(kCostUnit)))),
      price_(static_cast<std::size_t>(sections_.count()), 0),
      tracks_(static_cast<std::size_t>(sections_.count()) * 2),
      target_place_(trains.size()),
      visited_(trains.size()) {
  for (std::size_t i = 0; i < trains.size(); ++i) {
    for (int heading = 0; heading < kNumHeadings; ++heading) {
      const RailSections::Place& place =
          sections_.at(encode_state(trains[i].target_cell, heading));
      if (place.section >= 0) target_place_[i] = place;
    }
  }
}

bool SectionPrices::ends_ahead(int train, const RailSections::Place& place) const {
  const RailSections::Place& target = target_place_[static_cast<std::size_t>(train)];
  return target.section == place.section &&
         facing(place.direction, place.position, target.position);
}

void SectionPrices::insert(int train, const Path& path) {
  std::vector<int>& visited = visited_[static_cast<std::size_t>(train)];
  Visit visit;
  const auto close = [&]() {
    if (visit.section < 0) return;
    visited.push_back(visit.section * 2 + visit.direction);
    track(visit.section, visit.direction).visits.push_back(std::move(visit));
  };
  for (std::size_t k = 0; k < path.states.size(); ++k) {
    const RailSections::Place& place = sections_.at(path.states[k]);
    if (place.section != visit.section || place.direction != visit.direction) {
      close();
      visit = Visit{};
      visit.train = train;
      visit.section = place.section;
      visit.direction = place.direction;
      visit.enter = path.start_time + static_cast<int>(k);
    }
    if (place.section >= 0) visit.positions.push_back(place.position);
  }
  // The last run is dropped on purpose: a path that ends inside a section ends its trip there.
}

void SectionPrices::erase(int train) {
  for (const int index : visited_[static_cast<std::size_t>(train)]) {
    std::vector<Visit>& visits = tracks_[static_cast<std::size_t>(index)].visits;
    visits.erase(std::remove_if(visits.begin(), visits.end(),
                                [&](const Visit& visit) { return visit.train == train; }),
                 visits.end());
  }
  visited_[static_cast<std::size_t>(train)].clear();
}

Cost SectionPrices::meeting_cost(int train, int from, int to, int time) const {
  const RailSections::Place& place = sections_.at(to);
  if (place.section < 0) return 0;
  const std::vector<Visit>& opposing = track(place.section, 1 - place.direction).visits;
  if (opposing.empty()) return 0;
  const bool inside = from >= 0 && sections_.at(from).section == place.section;
  int meetings = 0;
  for (const Visit& visit : opposing) {
    if (inside ? visit.enter != time : (time < visit.enter || time > visit.leave())) continue;
    if (facing(place.direction, place.position, visit.position(time))) ++meetings;
  }
  if (meetings == 0 || ends_ahead(train, place)) return 0;
  return meetings * (base_ + price_[static_cast<std::size_t>(place.section)]);
}

int SectionPrices::next_meeting(int train, int state, int time) const {
  int next = std::numeric_limits<int>::max();
  const RailSections::Place& place = sections_.at(state);
  if (place.section < 0) return next;
  for (const Visit& visit : track(place.section, 1 - place.direction).visits) {
    if (visit.enter > time && visit.enter < next &&
        facing(place.direction, place.position, visit.positions.front())) {
      next = visit.enter;
    }
  }
  return next == std::numeric_limits<int>::max() || ends_ahead(train, place)
             ? std::numeric_limits<int>::max()
             : next;
}

const SectionPrices::Visit* SectionPrices::visit_of(int train, int section, int time) const {
  for (int direction = 0; direction < 2; ++direction) {
    for (const Visit& visit : track(section, direction).visits) {
      if (visit.train == train && visit.enter <= time && time <= visit.leave()) return &visit;
    }
  }
  return nullptr;
}

int SectionPrices::meeting_section(int a, int b, int time) const {
  for (const int index : visited_[static_cast<std::size_t>(a)]) {
    const int section = index / 2;
    const Visit* first = visit_of(a, section, time);
    if (first == nullptr) continue;
    const Visit* second = visit_of(b, section, time);
    return second != nullptr && second->direction != first->direction ? section : -1;
  }
  return -1;
}

void SectionPrices::raise(int section, int a, int b, Cost amount) {
  Cost& price = price_[static_cast<std::size_t>(section)];
  price = std::min(price + amount, kMaxPrice);
  if (threshold_ < 0 || price < threshold_) return;
  int longest = 0;
  for (int direction = 0; direction < 2; ++direction) {
    for (const Visit& visit : track(section, direction).visits) {
      if (visit.train == a || visit.train == b) {
        longest = std::max(longest, static_cast<int>(visit.positions.size()));
      }
    }
  }
  price = std::max(price, longest * kCostUnit);
}

void SectionPrices::scale(double factor) {
  const auto scaled = [&](Cost value) {
    return static_cast<Cost>(std::llround(
        std::min(static_cast<double>(value) * factor, static_cast<double>(kMaxPrice))));
  };
  base_ = scaled(base_);
  for (Cost& price : price_) price = scaled(price);
}

}  // namespace rail_recovery
