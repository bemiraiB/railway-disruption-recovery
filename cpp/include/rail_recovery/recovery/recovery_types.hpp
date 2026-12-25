// Plain data types of the recovery step that makes the first plan after a breakdown.
//
// Purpose:
//   Define the request and the result of LnsSession::run_recovery(): which method makes the
//   plan, its limits, and what it did.
//
// Inputs:
//   None (header of plain structs and enums).
//
// Outputs:
//   Types used by SafeMix, CollisionSearch, LnsSession and the bindings.
//
// Example:
//   RecoveryRequest request;
//   request.method = RecoveryMethod::kSafeMix;
//   request.max_seconds = 1.0;

#pragma once

#include <vector>

#include "rail_recovery/pricing/pricing_types.hpp"

namespace rail_recovery {

enum class RecoveryMethod : int {
  kSafeMix = 0,          // ours: new routes where they fit, safe-plan paths where nothing does
  kPricedSafeMix = 1,    // ours, optional layer: prices improve the plan that is mixed
  kCollisionSearch = 2,  // rival: MAPF-LNS2 (Li et al., AAAI 2022), rebuilt for trains
  kPartialReplan = 3,    // rival: partial replanning of the Flatland 2020 winner, rebuilt
  kPush = 4,             // rival: the recursive pushing of PUSH, adapted to trains
};

// What a train avoids after a push has failed.
enum class PushBanKind : int {
  kStep = 0,   // meeting the pushed train at that time step, as in the paper
  kVisit = 1,  // meeting it on that cell during the whole stay
  kTrain = 2,  // the pushed train altogether
};

struct PushSettings {
  int visits = 10;  // the paper's M: how often one train may be planned in one call
  PushBanKind ban = PushBanKind::kStep;
  bool draw_late = true;    // later trains are drawn more often; the paper draws all alike
  bool bounded = true;      // give up a chain once the trains must arrive later in total
  bool first_pass = true;   // first every late train once, by priority
  double call_seconds = 0.1;
};

struct RecoveryRequest {
  RecoveryMethod method = RecoveryMethod::kSafeMix;
  double max_seconds = 1.0;
  // Safe-mix: at most this many mixes, each with another random order; the best one counts.
  // Only the first one may use the time set aside by improve_seconds.
  int mixes = 1;
  // Safe-mix: how often a train may push others away before it takes its safe path.
  // 0: it takes the safe path as soon as it finds no free route.
  int max_pushes = 0;
  // Safe-mix: before every mix but the first, remove clashes from the late timetable with the
  // collision search until this many rounds in a row brought no progress. 0: never. The
  // first mix always uses the timetable itself, so that a valid plan is there at once.
  int patience = 0;
  // Safe-mix: spend up to this long on repeated safe-mix, which makes a valid plan better.
  double improve_seconds = 0.0;
  // Repeated safe-mix: the price of one clash, in time steps, is drawn between these two.
  double lowest_price = 3.0;
  double highest_price = 100.0;
  // Keep trains out of the cell of a broken-down train until it can move again.
  bool walls = true;
  // Priced safe-mix: time between two mixes, and the settings of the prices.
  double mix_every_seconds = 1.0;
  PricingRequest pricing;
  // Collision search: trains replanned per round (MAPF-LNS2 uses 8).
  int group_size = 8;
  PushSettings push;
  // Safe-mix: improve the first plan with PUSH instead of repeated safe-mix (a test of the parts).
  bool improve_with_push = false;
};

struct RecoveryResult {
  bool complete = false;    // the method ended with a valid plan before the time was up
  bool adopted = false;     // that plan had less delay than the session's plan and replaced it
  int mixes = 0;            // finished mixes
  int safe_paths = 0;       // trains on their safe path in the plan found
  int pushes = 0;           // trains taken out to make room for another one
  int searches = 0;         // single-train searches
  int improve_rounds = 0;   // repeated safe-mix: tries
  int improve_kept = 0;     // ... that made the plan better
  int rounds = 0;           // collision search or pricing rounds
  int clashes_at_start = 0;  // clashing pairs of trains in the late timetable
  int clashes_at_end = 0;    // collision search: pairs left when it stopped
  long long delay_before = 0;
  long long delay_after = 0;
  double first_plan_seconds = -1.0;  // when the first valid plan was ready; -1: never
  double seconds = 0.0;
};

// For every cell the first time step another train may be on it: the repair time of the
// broken-down train that stands there, and 0 for all other cells.
std::vector<int> breakdown_walls(int num_cells, const std::vector<PricedTrain>& trains,
                                 int current_time);

}  // namespace rail_recovery
