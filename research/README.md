# Research scripts

Scripts that were used once, kept exactly as they ran so that a result can be traced to the code behind it
([ADR-0013](../docs/adr/0013-keep-evidence-as-it-ran.md)). They are not part of the package, are not tested or
formatted, and contain paths of the machines they ran on.

| Folder | What it did | Result |
|---|---|---|
| `2026-12-20-controller-reanalysis/` | Re-analysis of the controller's data, literature screen | [page](../docs/results/2026-12-20-controller-reanalysis/index.md) |
| `2026-12-23-displib-diagnosis/` | Looked for the weak points of the first DISPLIB solver | [next test](../docs/results/2026-12-23-displib-order/index.md) |
| `2026-12-23-train-order/` | Analysis of the order search in the simulator | [page](../docs/results/2026-12-23-train-order/index.md) |
| `2026-12-24-recovery-measure/` | Fair recovery measure and the safe-mix prototype | [page](../docs/results/2026-12-24-recovery-measure/index.md) |
| `2026-12-25-novelty-search/` | Search for the closest published work | [design](../docs/design/sprint-rail.md#what-is-known-and-what-is-ours) |
| `2026-12-25-indian-lines/` | Built the 9 Indian lines and their problems | [page](../docs/results/2026-12-25-indian-lines/index.md) |
| `2026-12-25-indian-lines-diagnosis/` | Found out why that test failed | [page](../docs/results/2026-12-25-indian-lines/index.md) |
| `2026-12-25-sprint-rail/` | Problems and analysis of the final test | [page](../docs/results/2026-12-25-sprint-rail/index.md) |
| `2026-12-26-controller-rules/` | Model of a controller's published rules | [page](../docs/results/2026-12-26-controller-rules/index.md) |
| `2026-12-26-train-priority/` | Corrected model of the rules, practice runs and analysis for train priority | [page](../docs/results/2026-12-26-train-priority/index.md) |
| `2026-12-26-displib-benchmark/` | Solver variant and scripts for all 112 DISPLIB cases | [page](../docs/results/2026-12-26-displib-benchmark/index.md) |
| `2026-12-26-wabtec-diagnosis/` | Swapped parts of the solver to explain the Wabtec cases | [page](../docs/results/2026-12-26-wabtec-diagnosis/index.md) |
| `2026-12-27-demo/` | Source of the demo page, without its line data | [page](../docs/results/2026-12-27-demo/index.md) |

A new one-off analysis goes into `research/<date>-<topic>/`. Code that will be used again belongs in `src/` with tests.
