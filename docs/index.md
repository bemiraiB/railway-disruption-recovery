# Railway disruption recovery

When a train breaks down, every train behind it is delayed. This project repairs the timetable
with **MAPF-LNS** (multi-agent path finding with large neighbourhood search) on the
[Flatland 3](https://flatland.aicrowd.com/) railway simulator, and adds a **learned,
budget-conditioned controller**: at each step of the search it looks at how much computing time
is left and how the search is going, and chooses how many trains to replan together.

!!! tip "New here?"
    Start with the tutorial [Your first repair](tutorials/first-repair.md). It takes about ten
    minutes and needs nothing but this repository.

## How the pieces fit

```mermaid
flowchart LR
    F[Flatland 3 scenario<br/>with a breakdown] --> S[Safe first plan<br/>trains wait their turn]
    S --> L[LNS search<br/>replan a group of trains]
    L -->|better plan| L
    C[Controller<br/>group size, order] -->|every epoch| L
    L --> R[Best plan when<br/>time runs out]
```

## Where to go next

| I want to... | Read |
|---|---|
| learn the basics by doing | [Tutorial](tutorials/first-repair.md) |
| run one pipeline stage | [How-to guides](how-to/run-a-sweep.md) |
| look up a class, config key or output column | [Reference](reference/python-core.md) |
| understand the design and why | [Explanation](explanation/architecture.md), [Design](design/budget-controller.md), [ADRs](adr/README.md) |
