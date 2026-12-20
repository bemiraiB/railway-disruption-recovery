# Architecture

The diagrams follow the [C4 model](https://c4model.com/): each level zooms into one box of the
level above. Decisions behind them are in the [ADRs](../adr/README.md).

## Level 1: system context

```mermaid
flowchart TB
    researcher([Researcher]) -->|configs, commands| system[Railway disruption recovery]
    system -->|scenarios, simulation| flatland[(Flatland 3 simulator)]
    system -->|results, reports, figures| researcher
    system -->|optional run logs| mlflow[(MLflow file store)]
    system -->|optional large runs| cloud[(Google Compute Engine VM)]
```

## Level 2: containers

```mermaid
flowchart LR
    cli[rail-recovery CLI<br/>Python] --> experiments[experiments package<br/>pipelines]
    experiments --> core[core package<br/>pure Python + NumPy]
    experiments --> adapters[adapters package]
    adapters --> cpp[_lns_core<br/>C++17 MAPF-LNS via pybind11]
    adapters --> flatland[(Flatland 3)]
    experiments --> files[(results/ and models/<br/>CSV, JSON, NPZ)]
```

## Level 3: components of the core

```mermaid
flowchart TB
    episode[episode.run_episode<br/>clock, epochs, scoring] --> port[session.SearchSession<br/>port]
    episode --> controller[policies.Controller]
    controller --> fixed[Fixed / BudgetTable]
    controller --> schedule[Schedule]
    controller --> bandit[Thompson bandit]
    controller --> learned[Learned controller]
    learned --> features[features.extract_features]
    learned --> model[model.CostModel<br/>NumPy inference]
    episode --> observation[observation.ObservationTracker]
    port -. implemented by .-> cpp[adapters.lns.CppLnsSession]
    port -. implemented by .-> fake[tests.fakes.FakeSession]
```

## Level 4: code

The code level is the [reference](../reference/python-core.md), generated from docstrings.

## Rules that keep this shape

* **Layers import downwards only**: `core` never imports `adapters`, `experiments`, Flatland or
  the C++ module ([ADR-0002](../adr/0002-layered-architecture.md)); a test enforces it.
* **One clock**: every method is timed and scored by `run_episode`
  ([ADR-0004](../adr/0004-decision-epochs.md)).
* **Small files**: no file over 300 lines and every file starts with a Purpose / Inputs / Outputs
  / Example header ([ADR-0008](../adr/0008-engineering-guardrails.md)); CI enforces both.
