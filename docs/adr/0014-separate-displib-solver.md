# ADR-0014: A separate solver for DISPLIB cases

*   **Status:** Proposed
*   **Date:** 2026-12-26. It records a choice made on 2026-12-23; the options were written down afterwards.

## Context and problem statement

The simulator solver assumes cells, whole time steps and one speed. DISPLIB cases have track sections, running times in
seconds and no grid. The methods had to be tested on real railway problems too.

## Options

1.  Generalise `cpp/` to both models.
2.  Convert DISPLIB cases into cells and steps.
3.  Write a second, small program with the same methods.

## Decision

Option 3. Option 1 would slow down or complicate the search whose behaviour the golden tests pin. Option 2 rounds times,
so the plans could not be compared with published scores.

## Consequences

*   Plans are checked under the exact DISPLIB rules, and scores can be compared with published ones.
*   Each method exists twice. A result in one solver says nothing about the other, so both are tested and reported apart.
*   A change of the method has to be made in both places.
