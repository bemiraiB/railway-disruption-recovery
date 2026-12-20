// Portable random numbers.
//
// std::mt19937_64 produces the same sequence on every platform, but the standard
// distributions and std::shuffle do not. These helpers keep runs reproducible
// across compilers for a given seed.
//
// Purpose:
//   Give reproducible random numbers on every compiler for a given seed.
//
// Inputs:
//   A 64-bit seed.
//
// Outputs:
//   Uniform integers and reals, and in-place shuffles.
//
// Example:
//   Random random(7);
//   random.shuffle(order);

#pragma once

#include <cstdint>
#include <random>
#include <utility>
#include <vector>

namespace rail_recovery {

class Random {
 public:
  explicit Random(std::uint64_t seed) : engine_(seed) {}

  // Uniform integer in [0, bound), for bound > 0.
  std::uint64_t below(std::uint64_t bound) {
    const std::uint64_t limit = UINT64_MAX - UINT64_MAX % bound;
    std::uint64_t value = engine_();
    while (value >= limit) value = engine_();
    return value % bound;
  }

  // Uniform real in [0, 1).
  double uniform() { return static_cast<double>(engine_() >> 11) * 0x1.0p-53; }

  template <typename T>
  void shuffle(std::vector<T>& values) {
    for (std::size_t i = values.size(); i > 1; --i) {
      const std::size_t j = static_cast<std::size_t>(below(i));
      std::swap(values[i - 1], values[j]);
    }
  }

 private:
  std::mt19937_64 engine_;
};

}  // namespace rail_recovery
