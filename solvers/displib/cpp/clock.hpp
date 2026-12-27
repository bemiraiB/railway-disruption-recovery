// clock.hpp: a deadline shared by all parts of one run, and the random generator.
#pragma once
#include <chrono>
#include <random>

using Random = std::mt19937_64;

class Deadline {
 public:
#ifdef COUNTED_CLOCK  // for tests: every look at the clock takes 0.1 ms, so a run can be repeated exactly
  double seconds() const { return 1e-4 * static_cast<double>(++looks_); }

 private:
  mutable long long looks_ = 0;
#else
  Deadline() : start_(std::chrono::steady_clock::now()) {}
  double seconds() const {
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - start_).count();
  }

 private:
  std::chrono::steady_clock::time_point start_;
#endif
};
