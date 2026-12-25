# ADR-0012: Hand over to the train-order search when route repair stalls

*   **Status:** Proposed
*   **Date:** 2026-12-25

## Context and problem statement

Safe-mix and LNS replan the routes of a few trains at a time. On railway lines the lateness that is
left after a few seconds comes mostly from who goes first, which they hardly change. The
train-order search does change it. In the simulator, with many trains and routes, route repair keeps
improving until the end and the order search only takes its time away.

## Options

1.  Always give the order search a fixed share of the time.
2.  Probe both and return to the one that gains more.
3.  Hand over when a short window of route repair gains little, and after 70 % of the time at the latest.

## Decision

Option 3. In practice runs, a share of 50 to 60 % was best on railway problems and made simulator
results 5 to 15 % worse, so no fixed share suits both. Probing gave no reliable gain over option 3.

## Consequences

*   One setting for all problems: windows of 5 %, a least gain of 0.5 % of the avoidable lateness.
*   The rule doesn't depend on the route repair, so the rivals can use it too, and gain from it too.
    The order search is a known idea; only its combination with safe-mix is ours.
*   In the simulator the 30 % kept for the order search costs a little when route repair never stalls.
*   Code: `adapters/lns/handover.py`; settings: `HandoverSettings`.
