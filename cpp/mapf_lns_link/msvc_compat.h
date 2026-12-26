// Standard headers that the MAPF-LNS sources expect to be included already.
//
// Purpose:
//   The MAPF-LNS code was written for GCC, which pulls these headers in
//   indirectly; MSVC does not. This header is force-included when building the
//   optional _mapf_lns module, so the third-party sources stay unchanged.
//
// Inputs:
//   None.
//
// Outputs:
//   None (declarations only).
//
// Example:
//   cl /FImsvc_compat.h ...
#pragma once
#include <algorithm>
#include <ciso646>
#include <cmath>
#include <ctime>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <numeric>
#include <random>
#include <set>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#undef _MT
