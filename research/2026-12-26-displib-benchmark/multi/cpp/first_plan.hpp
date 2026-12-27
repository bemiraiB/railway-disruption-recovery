// first_plan.hpp: the first valid plan, train by train.
#pragma once
#include <vector>

#include "clock.hpp"
#include "occupancy.hpp"
#include "route_search.hpp"

// Plans the trains one by one in `order` without clashes around those already in `plans`.
// A train that finds no way takes the trains in its way out; they are planned again later.
// False when that has not ended by `until`.
bool plan_in_order(const Problem& problem, const std::vector<int>& order, Random& random,
                   const Deadline& clock, double until, std::vector<Plan>& plans);
