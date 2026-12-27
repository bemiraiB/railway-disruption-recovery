// priority.cpp: implementation of priority.hpp.
#include "priority.hpp"

#include <fstream>
#include <sstream>
#include <stdexcept>

namespace {
constexpr int kHighestWeight = 10000;  // keeps every sum far inside 64 bits

[[noreturn]] void refuse(const std::string& file, int line, const std::string& why) {
  throw std::runtime_error(file + ":" + std::to_string(line) + ": " + why);
}
}  // namespace

PriorityPolicy PriorityPolicy::load(const std::string& file) {
  std::ifstream in(file);
  if (!in) throw std::runtime_error("cannot open " + file);
  PriorityPolicy policy;
  std::string text;
  for (int line = 1; std::getline(in, text); ++line) {
    std::istringstream words(text.substr(0, text.find('#')));
    std::string word;
    if (!(words >> word)) continue;
    int number = 0;
    int weight = 0;
    std::string rest;
    if (word != "class" || !(words >> number >> weight) || words >> rest) {
      refuse(file, line, "expected: class NUMBER WEIGHT");
    }
    if (weight < 1 || weight > kHighestWeight) refuse(file, line, "the weight must be 1 to 10000");
    if (!policy.weight_of_class_.emplace(number, weight).second) refuse(file, line, "class given twice");
  }
  if (policy.weight_of_class_.empty()) throw std::runtime_error(file + ": no classes");
  return policy;
}

int PriorityPolicy::weight(int train_class) const {
  const auto found = weight_of_class_.find(train_class);
  if (found == weight_of_class_.end()) {
    throw std::runtime_error("no weight for class " + std::to_string(train_class));
  }
  return found->second;
}

std::vector<int> load_classes(const std::string& file, std::size_t trains) {
  std::ifstream in(file);
  if (!in) throw std::runtime_error("cannot open " + file);
  std::vector<int> classes;
  std::string text;
  while (std::getline(in, text)) {
    std::istringstream words(text);
    int number = 0;
    if (!(words >> number)) throw std::runtime_error(file + ": a line without a class");
    classes.push_back(number);
  }
  if (classes.size() != trains) throw std::runtime_error(file + ": not one class per train");
  return classes;
}

void apply_priority(const PriorityPolicy& policy, const std::vector<int>& classes, Problem& problem) {
  for (std::size_t i = 0; i < problem.trains.size(); ++i) {
    problem.trains[i].weight = policy.weight(classes.at(i));
  }
}
