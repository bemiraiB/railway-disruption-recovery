# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Results

- 25 experiments and analyses are recorded in `docs/results/index.md`, each with its verdict. The learned controller and three headroom checks
  failed; SPRINT-Rail passed its rule on Indian lines and failed its rule in the simulator.
- Train priority passed its rule: 28.8 % (lines) and 25.9 % (networks) less weighted lateness than a model of the controller's rules. Rivals with the
  same additions are level or better.
- All 112 DISPLIB cases: 3 wins, 55 ties and 54 losses against the best known scores at 60 s.
- Correction: against the better of the rules and doing nothing, the gain on lines is 27.1 %. The 36 and 39 % of the first comparison with the
  rules came from a wrong 30-minute limit and are replaced.
- Correction: the gains of MAPF-ARP on trains (23 December) came mostly from improving a poor timetable, not from
  recovery. The pages carry a warning.

### Changed

- The LNS engine now follows MAPF-LNS (Li et al., IJCAI 2021) by default: agent-based,
  map-based and random neighbourhoods chosen by adaptive LNS, strictly-better acceptance with
  early stop, a per-iteration time limit of a hundredth of the budget, random A\* tie-breaking
  and a random-order prioritized first plan. The earlier rules are kept as
  `SearchMode.LEGACY` (`engine: legacy` in sweep configs); the existing sweep configs, the
  scenario generator and the controller experiments are pinned to it, so earlier results
  reproduce exactly.

### Added

- SPRINT-Rail: safe-mix recovery, handover to a train-order search, and the rivals MAPF-LNS2, PUSH and partial replanning for trains
  (`scripts/run_recovery_check.py`, `docs/design/sprint-rail.md`).
- Train priority in the DISPLIB solver: weighted lateness, set in `solvers/displib/config/india.priority`, with 5 tests (ADR-0015).
- A solver variant for the Siemens and Swiss DISPLIB cases (`research/2026-12-26-displib-benchmark/`, ADR-0016).
- Source of the demo page, without its line data (`research/2026-12-27-demo/`).
- `solvers/displib/`: a second solver for public railway cases, with 12 tests, an independent plan checker and a CI job.
- `research/`: one-off scripts kept as they ran (ADR-0013).
- Documentation: architecture on the arc42 outline, design pages for SPRINT-Rail and the DISPLIB solver, register of experiments, work
  log, catalogue of automated tests, data and licences, ADRs 0010 to 0014.
- First-plan solvers from MAPF-LNS: Push and Swap in our engine
  (`InitialSolution.PUSH_AND_SWAP`, adapted from Okumura's MIT-licensed PPS code), and an
  optional module `rail_recovery._mapf_lns` that compiles the original EECBS, PPS and PP
  solvers unchanged from the submodule (`-Ccmake.define.RAIL_WITH_MAPF_LNS=ON`; off by
  default, non-commercial use only). `LnsSession.initialize_with_plan` starts LNS from a plan
  made elsewhere. The Table 4 results now start from the paper's solver for every row.
- Adaptive Resource Pricing (MAPF-ARP, arXiv 2612.01756) in the C++ engine
  (`solve_priced`, `PricingSettings.paper()`), with railway additions that can be switched on
  one by one: timetable start, prices on single-track sections, interval search and clash repair
  (`PricingSettings.trains()`). Design: `docs/design/mapf-arp-trains.md`; comparison:
  `scripts/run_pricing_check.py`.
- An independent plan check (`rail_recovery.core.plan_check`) and the `delay_walk`
  neighbourhood (random walks from a train drawn in proportion to its delay).
- `initial_plan.polish_seconds` in scenario configs, and 200- and 400-train scenarios with a
  polished timetable.
- Classic MAPF mode (agents stay at their targets) and a MovingAI map reader
  (`rail_recovery.adapters.movingai`).
- Exact reproduction of the MAPF-LNS paper's Table 4 (`configs/parity/paper_table4.yaml`):
  per-row neighbourhood size and reference first-plan solver, runs that find no plan recorded
  as unsolved, a paper-comparison table, and the results page
  `docs/results/2026-12-22-mapf-lns-table4/`.
- Parity check against the MAPF-LNS reference program (`scripts/run_parity.py`,
  `configs/parity/paper_maps.yaml`), its how-to guide, an explanation page listing every
  difference, and the results page `docs/results/2026-12-21-mapf-lns-parity/`.

## [controller-v0.1.0] - 2026-12-20

First complete version of the controller, evaluated in one full run on 50 unseen
scenarios (`docs/results/2026-12-20-full-run/`). The learned controller does not yet beat
the best fixed setting at short budgets (-1.25 %, 95 % lower bound -3.46 %); the oracle
shows about 4 % headroom.

### Added

- Budget-conditioned controller and its pipeline: step-wise C++ `LnsSession`, the episode loop,
  12 observation features, fixed, budget-table, schedule, Thompson-bandit and learned
  controllers, rollout labels with a DAgger round, model training, gates and a held-out
  evaluation with bootstrap bounds and Holm-corrected tests (`rail-recovery` command).
- Package restructured into `core`, `adapters` and `experiments` layers, with a test that
  enforces the layering.
- Guardrails in CI: no file over 300 lines, a Purpose/Inputs/Outputs/Example header in every
  file, and `mypy --strict`.
- Documentation site (MkDocs Material, Diataxis, C4 diagrams), optional MLflow run tracking,
  cloud scripts and a Terraform stack for a self-deleting training VM.
- Results page of the first full run, with checksums of every artifact; the full
  artifact archive is attached to the `controller-v0.1.0` release.
- Design of the budget-conditioned search controller (`docs/design/`), reviewed with the Elephant-Goldfish protocol (`docs/design/reviews/`), and architecture decision records 0001-0009 (`docs/adr/`).

## [0.1.0] - 2026-12-19

### Added

- Baseline test bench for disruption recovery:
  - C++ anytime MAPF-LNS replanner (`cpp/`): space-time A*, delay propagation after breakdowns, large neighbourhood search with configurable group size, neighbourhood rule and replanning order, and anytime-curve logging. Exposed to Python as `rail_recovery._lns_core` and built by pip through scikit-build-core.
  - `rail_recovery.solver`: Python types for replanning problems and results, and `solve()`.
  - `rail_recovery.env`: Flatland 3 environment construction, plan execution with deviation and breakdown detection, and seeded disruption scenarios from YAML configs.
  - `rail_recovery.baselines.FixedPolicy` and `rail_recovery.evaluation` metrics, budget sweep and figure.
  - `scripts/run_baseline_sweep.py` with baseline and smoke configs in `configs/`.
  - Tests for the planner, Flatland rule compatibility, determinism and the sweep; CI runs a smoke sweep.
  - `docs/test_bench.md`.

- Fully pinned `requirements.txt` so the whole environment installs with one command, with its inputs in `requirements/`.

- Project structure for a Python package (`src/rail_recovery`) with a C++ core (`cpp/`) built through pybind11.
- `pyproject.toml` with pinned Flatland 3 (`flatland-rl==3.0.15`) and development tooling (pytest, Ruff, pre-commit).
- MAPF-LNS, MAPF-LNS2, the Flatland 2020 solution and mapf-lns-unified as pinned git submodules under `third_party/`.
- Smoke tests and a GitHub Actions workflow for linting, tests and the C++ build.
- Repository standards: `.editorconfig`, `.gitattributes`, `.pre-commit-config.yaml`, contribution guide, citation file, and issue and pull request templates.
- MIT license and third-party notices.
