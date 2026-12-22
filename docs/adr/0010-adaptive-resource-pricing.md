# ADR-0010: Adaptive resource pricing before LNS

*   **Status:** Proposed
*   **Date:** 2026-12-23

## Context and problem statement

With 400 trains MAPF-LNS improves a disrupted plan slowly: about three quarters of the delay is
still there after 30 s. Choosing its group size or replanning order better did not help. MAPF-ARP
(arXiv 2612.01756) reports less delay in seconds on robot maps.

## Options

1.  Link the authors' program. Their new files are MIT, but they need MAPF-LNS2 classes under a
    non-commercial licence, and they know no headings, breakdowns or off-map trains.
2.  Write the method in our own engine.

## Decision

Option 2. The published method is complete and is the default of the C++ request. Railway
additions are separate switches, so a comparison can tell the two apart. The priced plan replaces
the session's plan only when it is valid and better.

## Consequences

*   The engine stays MIT-licensed, and existing results do not change: nothing calls the new code
    unless asked.
*   About 2,000 lines of C++ to maintain, with an exact cost check between the two searches.
*   Details and differences from the paper: [design](../design/mapf-arp-trains.md).
