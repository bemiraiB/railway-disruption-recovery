# Pass rule for MAPF-ARP on trains

Written on 22 December 2026, before any run on the test scenarios. The method and its settings
are frozen (`PricingSettings.trains()`); they were chosen on other scenarios (200 trains: seeds
8000-8003, 400 trains: seeds 8200-8205).

## Question

With 400 trains after a breakdown, does the new method reach in **10 seconds** the total delay
that the current engine (MAPF-LNS) reaches in **30 seconds**?

## Set-up

| Item | Value |
|---|---|
| Test scenarios | 400 trains: seeds 8300-8319; 200 trains: seeds 8100-8119 (`large_*_polished.yaml`) |
| Solver seeds | 3 per scenario and method |
| Machine | the same for every run; one run per pinned core, order shuffled |
| Clock | starts with the first plan, for every method |
| Rival | MAPF-LNS, adaptive rules, group size 4 and 8, 30 s; the size with the lower mean delay at the compared time counts, which favours the rival |

A seed that gives no scenario (no disruption, or no timetable) is dropped for every method.
Scores are averaged over solver seeds first, then compared per scenario as
`ln(delay of new method / delay of rival)`. Confidence intervals are 95 % bootstrap intervals
over scenarios.

## Rules

1. **Goal (400 trains).** Pass when the whole interval of *new method at 10 s* against *rival at
   30 s* is at or below 0.
2. **Equal time.** The same comparison with both at 10 s, for 200 and for 400 trains.
3. **Valid plans.** Every plan of every method passes the independent check in
   `rail_recovery.core.plan_check`, which shares no code with the planner. One bad plan fails the whole test.
4. **On time.** No run of the new method takes more than 10.5 s.

Rules 1, 3 and 4 decide. Rule 2 is reported. The other methods show where a gain comes from and
decide nothing:

| Method (10 s) | What it leaves out |
|---|---|
| `arp_paper` | all of our additions: the published method, then LNS |
| `arp_no_sections` | the prices on whole single-track sections |
| `arp_scratch` | the timetable start |
| `repair_only` | the prices: every train takes its shortest route, then the clashes are repaired |

The new method is also run for 30 s, to see what more time gives.
