# ADR-0015: Weighted lateness for train priority

*   **Status:** Proposed
*   **Date:** 2026-12-26

## Context and problem statement

SPRINT-Rail counted all trains alike, so its gain over a model of the controller's rules came mostly from goods
trains. Indian Railways has an official order of train classes. How should the solver follow it?

## Options

1.  A strict order: no late second of a higher class for any gain of a lower one.
2.  Weighted lateness: each class has a weight, and the score is late seconds times weight.
3.  A limit on the lateness of each class.

## Decision

Option 2, with weights 16, 8, 4 and 1 in `solvers/displib/config/india.priority`. A strict order lets the lowest class wait
without end; very steep weights still give almost that order to those who want it. Limits can make a problem impossible to solve.

The policy is one file and one module (`priority.*`). The searches only see a weight per train and don't know about classes. All
rivals get the same weights.

## Consequences

*   The order is official, the numbers are ours. A railway can change them without touching a search.
*   Weights are whole numbers from 1 to 10,000, so a plan's score can be checked with DISPLIB's `coeff` field.
*   Without a priority file all weights are 1, and a test checks that equal weights change nothing.
*   Goods trains wait longer ([test](../results/2026-12-26-train-priority/index.md)).
*   The simulator has no train classes and is unchanged.
