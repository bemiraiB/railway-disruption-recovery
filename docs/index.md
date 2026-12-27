---
template: home.html
title: Home
hide:
  - navigation
  - toc
---

<div class="rr-home" markdown>

<div class="rr-stats">
  <div class="rr-stat"><span class="rr-stat__value">25</span><span class="rr-stat__label">experiments and analyses on record, the failed ones included</span></div>
  <div class="rr-stat"><span class="rr-stat__value rr-stat__value--signal">3.2 to 4.8%</span><span class="rr-stat__label">less lateness than rivals without an order search, average over 9 Indian lines</span></div>
  <div class="rr-stat"><span class="rr-stat__value">−1.25%</span><span class="rr-stat__label">learned controller against a fixed setting; stopped after three more checks</span></div>
  <div class="rr-stat"><span class="rr-stat__value">318</span><span class="rr-stat__label">automated tests, strict typing and CI on every change</span></div>
</div>

## The problem

When a train breaks down, every train behind it is delayed. **MAPF-LNS** (multi-agent path
finding with large neighbourhood search) repairs the timetable by repeatedly replanning a small
group of trains and keeping any improvement. How many trains to replan at once, and in which
order, decides how fast the delay falls, and the best choice depends on **how much computing
time is left**. This project first learned to make that choice
during the search. It did not pay off, so the work turned to the repair method itself:
**[SPRINT-Rail](design/sprint-rail.md)**.

```mermaid
flowchart LR
    F[Flatland 3 scenario<br/>with a breakdown] --> S[Safe first plan]
    S --> M[Safe-mix<br/>new routes for late trains]
    M --> L[LNS search<br/>replan a group of trains]
    L -->|better plan| L
    L -->|stalls| O[Train-order search<br/>who goes first]
    O --> R[Best plan when<br/>time runs out]
```

## Explore the documentation

<div class="grid cards" markdown>

-   :material-school-outline:{ .lg .middle } **Tutorial**

    ---

    Build the project and repair your first disrupted timetable in about ten minutes.

    [:octicons-arrow-right-24: Your first repair](tutorials/first-repair.md)

-   :material-wrench-outline:{ .lg .middle } **How-to guides**

    ---

    Run each pipeline stage: sweep, gates, labels, training, evaluation and cloud runs.

    [:octicons-arrow-right-24: Run a sweep](how-to/run-a-sweep.md)

-   :material-book-open-variant:{ .lg .middle } **Reference**

    ---

    Every class, config key and output column, generated from the code.

    [:octicons-arrow-right-24: Core package](reference/python-core.md)

-   :material-sitemap-outline:{ .lg .middle } **Architecture**

    ---

    C4 diagrams from system context down to components, and how the controller works.

    [:octicons-arrow-right-24: Architecture](explanation/architecture.md)

-   :material-chart-line:{ .lg .middle } **Results**

    ---

    Every experiment with its rule, runs and verdict, passed or failed.

    [:octicons-arrow-right-24: Register of experiments](results/index.md)

-   :material-scale-balance:{ .lg .middle } **Design and decisions**

    ---

    The reviewed design document and the architecture decision records behind it.

    [:octicons-arrow-right-24: Decision records](adr/README.md)

</div>

## Built to be checked

- **Reproducible.** Seeded scenarios, golden tests that pin solver behaviour, and a provenance
  record (`run_info.json`) next to every result.
- **Fair comparisons.** Strong baselines, held-out test scenarios, bootstrap confidence bounds
  and Holm-corrected tests instead of plain averages.
- **Engineered.** A C++ search core behind Python bindings, layered packages with an enforced
  architecture test, and a self-deleting cloud runner described in Terraform.

</div>
