# Checks made for the demo, 26 and 27 December 2026

The demo is a page in which one stops a train on the Dhaulpur to Jhansi line (188 trains) and sees SPRINT-Rail
make a new plan inside the browser. These checks show whether what it says is typical. They had **no pass rule**, they use one
line, and they are not a test of the method.

| Check | Runs | SPRINT-Rail better / equal / worse |
|---|---|---|
| 26 Dec: random stops of 30 to 120 minutes, against the better of doing nothing and the model of the rules | 36 stops, 5 s | 31 / 5 / 0 |
| 27 Dec: random one-hour daytime breakdowns, same comparison | 40 breakdowns | 34 / 3 / 3, median 39 % less weighted lateness |
| 27 Dec: the same 40, against MAPF-LNS as published, without train weights | 40 breakdowns | 34 / 3 / 3, median 9 % less |

An independent check accepted all 108 plans of the first row. The example in the guided story is the middle one of the
40 breakdowns; there MAPF-LNS is about level with SPRINT-Rail.

## What the demo brought to light

*   **Doing nothing can beat the rules.** For small delays our model of the controller's rules is worse than not replanning at all. This led to the
    [correction](../2026-12-26-train-priority/index.md#correction-of-27-december-doing-nothing-can-beat-the-rules) from 28.8 to 27.1 % on lines.
*   **Too many changes of station track.** SPRINT-Rail moves almost every train to another station track at some point, often without need, because the score
    doesn't count it. Changing that would change the method and need a new test.

## What to keep in mind

Goods trains, signals, spare time and every breakdown are assumed. The timetable is from about 2016. No records of real delays
are used. The counts come from the working notes; the single runs were not kept.

## Files

The source of the page is in `research/2026-12-27-demo/`. The page is not published on this site, and the line data is
[left out](../../explanation/data-and-licences.md).
