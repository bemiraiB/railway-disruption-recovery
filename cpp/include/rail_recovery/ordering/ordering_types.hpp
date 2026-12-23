// Plain data types of the train-order search.
//
// Purpose:
//   Define the request and the result of LnsSession::run_ordering. All times and delays are in
//   simulator steps, except the time limit.
//
// Inputs:
//   None (header of plain structs).
//
// Outputs:
//   Types shared by OrderSearch, LnsSession and the bindings.
//
// Example:
//   OrderingRequest request;
//   request.max_seconds = 5.0;

#pragma once

#include <limits>

namespace rail_recovery {

struct OrderingRequest {
  double max_seconds = std::numeric_limits<double>::infinity();
  int max_moves = -1;           // < 0: no limit
  double hot = 2.0;             // annealing temperature in steps of delay, at the start ...
  double cold = 0.2;            // ... and at the end
  double order_share = 0.05;     // share of order moves
  double reroute_share = 0.6;   // share of reroute moves; the rest are group moves
  int group = 3;                // most trains in a group move
  int push = 100;               // most steps a rerouted train may push another one
  double kick_share = 0.0;      // share of expensive order moves that are repaired by ...
  int kick_moves = 100;         // ... this many further moves before they are judged
  int kick_cost = 2000;         // most steps such a move may cost before the repair
  int delay_cap = 50;           // a late train is chosen by its delay, at most this many steps
  int margin = 100;             // a move is dropped early this many steps above its limit
  bool self_check = false;      // compare with a full recalculation after every kept move
};

struct OrderingResult {
  long long delay_before = 0;
  long long delay_after = 0;
  long long moves = 0;
  long long kept = 0;
  long long dropped = 0;   // moves that ended in a deadlock or got too expensive
  long long kicks = 0;
  long long improvements = 0;  // times a new best plan was found
  double seconds = 0.0;
};

}  // namespace rail_recovery
