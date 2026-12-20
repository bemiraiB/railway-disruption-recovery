---
template: home.html
title: Home
hide:
  - navigation
  - toc
---

<div class="rr-home" markdown>

<div class="rr-stats">
  <div class="rr-stat"><span class="rr-stat__value">50</span><span class="rr-stat__label">unseen test scenarios, 40 trains each, budgets 1 to 60 s</span></div>
  <div class="rr-stat"><span class="rr-stat__value rr-stat__value--signal">+4.0%</span><span class="rr-stat__label">headroom over the best fixed setting (hindsight oracle)</span></div>
  <div class="rr-stat"><span class="rr-stat__value">−1.25%</span><span class="rr-stat__label">learned controller v0.1 at short budgets, not yet significant</span></div>
  <div class="rr-stat"><span class="rr-stat__value">102</span><span class="rr-stat__label">automated tests, strict typing and CI on every change</span></div>
</div>

## The problem

When a train breaks down, every train behind it is delayed. **MAPF-LNS** (multi-agent path
finding with large neighbourhood search) repairs the timetable by repeatedly replanning a small
group of trains and keeping any improvement. How many trains to replan at once, and in which
order, decides how fast the delay falls, and the best choice depends on **how much computing
time is left**. Today that choice is fixed in advance. This project learns to make it during the
search.

```mermaid
flowchart LR
    F[Flatland 3 scenario<br/>with a breakdown] --> S[Safe first plan]
    S --> L[LNS search<br/>replan a group of trains]
    L -->|better plan| L
    C[Controller<br/>group size and order] -->|every epoch| L
    L --> R[Best plan when<br/>time runs out]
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

    The full evaluation against fixed settings, a schedule, bandits, a teacher and an oracle.

    [:octicons-arrow-right-24: Full run, 20 Dec 2026](results/2026-12-20-full-run/index.md)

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
