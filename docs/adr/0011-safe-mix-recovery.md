# ADR-0011: Safe-mix as the first plan after a breakdown

*   **Status:** Proposed
*   **Date:** 2026-12-24

## Context and problem statement

After a breakdown the planner has two plans: the safe one (delay propagation), which never clashes
but passes one train's delay on to everybody behind it, and the late timetable, which clashes.
MAPF-LNS starts from the safe plan and needs far longer than 10 s with 400 trains. The prices
method starts from the late timetable, but it is all or nothing: with one clash left when the time
is up, its plan is thrown away.

## Options

1.  Prices with a longer or better clash repair (ADR-0010).
2.  The MAPF-LNS2 repair: fewer and fewer clashes, but no valid plan until the last one is gone.
3.  Safe-mix: replan the clashing trains one by one, and let a train that finds no route fall back
    to its own path in the safe plan.

## Decision

Option 3. Every valid plan can serve as the safe plan, so the same step is then repeated to
improve the plan. LNS uses the time that is left. MAPF-LNS2, the partial replanning of the
Flatland 2020 winner and the prices method are kept as rivals behind the same interface.

## Consequences

*   There is a valid plan at every moment, and a short proof why.
*   The collision search of MAPF-LNS2 is also used inside safe-mix to prepare further mixes. The
    comparison with the rival therefore shows what the guarantee and the repetition add.
*   Repeating, pushing and falling back to a safe path are published for robots (MD-PIBT, EPIBT,
    PUSH, Compass). No part is claimed as new; what this
    project adds is the combination for trains with a timetable, and its test.
*   The recovery test counts only the lateness a breakdown adds to a good timetable. Earlier
    results on trains counted delay that was in the timetable before the breakdown.
*   Details: [design](../design/safe-mix.md).
