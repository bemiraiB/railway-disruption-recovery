// clock.hpp: a deadline shared by all parts of one run, and the random generator.
#pragma once
#include <chrono>
#include <random>

using Random = std::mt19937_64;

class Deadline {
 public:
  Deadline() : start_(std::chrono::steady_clock::now()) {}
  double seconds() const {
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - start_).count();
  }

 private:
  std::chrono::steady_clock::time_point start_;
};
