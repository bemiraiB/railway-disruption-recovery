# Architecture decision records

Each record explains one decision, the options weighed and the consequences
([ADR-0001](0001-record-architecture-decisions.md)).

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions (MADR) | Accepted |
| [0002](0002-layered-architecture.md) | Ports-and-adapters layering: core / adapters / experiments | Accepted |
| [0003](0003-stepwise-lns-session.md) | Step-wise C++ LNS session that can be cloned | Accepted |
| [0004](0004-decision-epochs.md) | Decide at fixed epochs, not every iteration | Accepted |
| [0005](0005-rollout-labels.md) | Labels from rollouts with common random numbers | Accepted |
| [0006](0006-model-and-inference.md) | Cost-sensitive MLP trained offline, run in NumPy | Accepted |
| [0007](0007-evaluation-protocol.md) | Data splits, baselines and statistics | Accepted |
| [0008](0008-engineering-guardrails.md) | Engineering guardrails enforced in CI | Accepted |
| [0009](0009-documentation-system.md) | Diátaxis docs built with MkDocs Material | Accepted |
| [0010](0010-adaptive-resource-pricing.md) | Adaptive resource pricing (MAPF-ARP) before LNS | Proposed |
| [0011](0011-safe-mix-recovery.md) | Safe-mix as the first plan after a breakdown | Proposed |
| [0012](0012-handover-to-order-search.md) | Hand over to the train-order search when route repair stalls | Proposed |
| [0013](0013-keep-evidence-as-it-ran.md) | Keep the evidence of a test exactly as it ran | Proposed |
| [0014](0014-separate-displib-solver.md) | A separate solver for DISPLIB cases | Proposed |
| [0015](0015-weighted-lateness-for-train-priority.md) | Weighted lateness for train priority | Proposed |
| [0016](0016-variant-for-several-tracks.md) | A separate variant for several tracks per step | Proposed |
