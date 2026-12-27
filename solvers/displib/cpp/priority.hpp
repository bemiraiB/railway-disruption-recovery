// priority.hpp: how much a late second of each train counts. The only place that knows train classes.
//
// The searches see one number per train (Train::weight, 1 when no priority is given) and
// minimise the weighted lateness: sum of weight * seconds late. So another railway changes
// a settings file, not a search.
//
// Settings file: lines "class NUMBER WEIGHT", weights are whole numbers above 0; '#' starts a comment.
// Class file: one line per train of the case, the class number first; the rest of the line is ignored.
#pragma once
#include <map>
#include <string>
#include <vector>

#include "problem.hpp"

class PriorityPolicy {
 public:
  // Throws std::runtime_error with the file and line when something is missing or not allowed.
  static PriorityPolicy load(const std::string& file);
  int weight(int train_class) const;

 private:
  std::map<int, int> weight_of_class_;
};

std::vector<int> load_classes(const std::string& file, std::size_t trains);

// Gives every train the weight of its class.
void apply_priority(const PriorityPolicy& policy, const std::vector<int>& classes, Problem& problem);
