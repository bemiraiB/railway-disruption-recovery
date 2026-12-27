# Railway Disruption Recovery

**Repairing railway timetables after a breakdown, within seconds**

📖 **Documentation: [bemiraib.github.io/railway-disruption-recovery](https://bemiraib.github.io/railway-disruption-recovery/)**

[![Docs](https://img.shields.io/badge/docs-bemiraib.github.io-ff4a1c)](https://bemiraib.github.io/railway-disruption-recovery/)
[![CI](https://github.com/bemiraiB/railway-disruption-recovery/actions/workflows/ci.yml/badge.svg)](https://github.com/bemiraiB/railway-disruption-recovery/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/bemiraiB/railway-disruption-recovery?include_prereleases&label=release)](https://github.com/bemiraiB/railway-disruption-recovery/releases)
![Status](https://img.shields.io/badge/status-research-orange)
![Language](https://img.shields.io/badge/language-Python-blue)
![Environment](https://img.shields.io/badge/environment-Flatland%203-informational)

---

## Overview

When a train breaks down or a section of track is blocked, a railway operator has a fixed window of time to produce a new, conflict-free schedule for every affected train. The quality of that schedule depends heavily on how the available computation time is spent.

The project began with **budget-conditioned search control**: a learned controller that picks, while **MAPF-LNS** (large
neighbourhood search for multi-agent path finding) runs, how many trains to replan together and in which order. That controller did
not beat a fixed setting, and three further checks found no gain to be had from the choice. The work then turned to the repair method itself. The
result is **SPRINT-Rail**.

## The method

1. **Safe plan.** Every train keeps its route and its place in the queue, so there is a valid plan at once.
2. **Safe-mix.** Late and clashing trains get new routes; a train that finds none falls back to its safe path.
3. **MAPF-LNS** improves the plan in short windows until it stalls.
4. **Train-order search** changes who goes first, until the time is up.

Its parts are published ideas; the project combines them for trains with a timetable and tests the result with rules fixed in
advance. See the [design](docs/design/sprint-rail.md) and the closest published work listed there.

## Results so far

All 25 experiments and analyses, failed ones included, are in the **[register of experiments](docs/results/index.md)**.

| Question | Answer |
|---|---|
| Does the learned controller beat a fixed setting? | **No**: 1.25 % worse at short budgets |
| Does choosing group size or order pay off at all? | **No**, in three checks with 40 to 400 trains |
| Does our engine match the original MAPF-LNS? | Yes: level after equal iterations, and level or better on all 28 rows of the paper's Table 4 |
| Does SPRINT-Rail beat rivals without an order search on 9 Indian lines? | Yes, by 3.2 to 4.8 % (average per line; 1.6 to 2.8 % by total minutes) |
| And rivals with the same order search? | **No**: they tie or do about 1 % better there |
| Can it follow India's official train priority? | Yes: 26 to 29 % less weighted lateness than our model of the rules (27 % on lines against the better of the rules and doing nothing). Goods trains wait longer, and rivals with the same additions do as well |
| How far is it from the best known DISPLIB scores? | 3 wins, 55 ties and 54 losses on 112 cases (60 s, one core); weak on the Wabtec cases |
| Does the order search help in the simulator? | **No**: 1.5 to 4.4 % worse than without it |

Goods trains, signals and breakdowns on the Indian lines are assumed. Nothing here has been compared with real controllers.

## Architecture

Python on top, C++ underneath. Two solvers run the same methods: one on Flatland 3 networks, one on real railway cases in the DISPLIB format.

```
 scripts/, rail-recovery CLI ─► experiments ─► core      settings, controllers, plan check (pure Python)
                                     └──────► adapters ─► _lns_core (C++17) and Flatland 3
 solvers/displib/scripts ─────► solve (C++20) on DISPLIB cases and Indian lines
```

The [architecture page](docs/explanation/architecture.md) has the C4 diagrams, quality goals, test architecture and risks;
the [decision records](docs/adr/README.md) give the reasons.

## Project status

| Phase | Scope | Status |
|---|---|---|
| 0-2 | Tooling, Flatland scenarios, MAPF-LNS engine | Done |
| 3 | Baselines: fixed settings, schedule, bandits | Done |
| 4 | Learned controller | Done, stopped after its checks failed |
| 5 | SPRINT-Rail, rivals and tests on three kinds of networks | Done, method frozen on 25 December 2026 |
| 6 | Train priority, all DISPLIB cases, demo page | Done on 27 December 2026 |
| 7 | Better data for Indian lines, final report | Next |

## Repository layout

```
railway-disruption-recovery/
├── configs/                 # Settings of every scenario and experiment (YAML)
├── cpp/                     # C++ solver for the simulator, with pybind11 bindings
├── docs/                    # Documentation site
│   ├── adr/                 #   decision records
│   ├── design/              #   one design document per module
│   ├── explanation/         #   architecture, data and licences
│   └── results/             #   one folder per experiment: rule, hashes, runs, verdict
├── infra/                   # Terraform for the training VM
├── research/                # One-off scripts, kept as they ran
├── scripts/                 # Command-line entry points
├── solvers/displib/         # C++ solver for public railway cases
├── src/rail_recovery/       # Python package: core, adapters, experiments
├── tests/                   # Automated tests
├── third_party/             # Pinned git submodules (MAPF-LNS, MAPF-LNS2, ...)
└── tools/                   # Repository checks
```

## Getting started

### Requirements

- Python 3.10 or 3.11
- Git
- A C++17 compiler: GCC or Clang on Linux and macOS, or Visual Studio Build Tools with the "Desktop development with C++" workload on Windows. pip compiles the C++ replanner during installation; CMake and pybind11 are fetched automatically.

### Installation

```bash
git clone --recurse-submodules https://github.com/bemiraiB/railway-disruption-recovery.git
cd railway-disruption-recovery
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install --no-deps -r requirements.txt
pre-commit install
```

That one command installs the package (compiling the C++ replanner into `rail_recovery/_lns_core`), Flatland 3, the development tools and the C++ build tools, all at pinned versions. After changing C++ code, run `pip install --no-deps -e .` again to rebuild it.

On Windows, if the build stops with "could not find any instance of Visual Studio" or "CMAKE_CXX_COMPILER not set", the Visual Studio Build Tools installation is incomplete. Repair it in the Visual Studio Installer, or run the install from the "x64 Native Tools Command Prompt" after `set CMAKE_GENERATOR=Ninja`. `--no-deps` is needed because `flatland-rl` 3.0.15 declares an outdated `pytest<5` requirement; every dependency is already pinned in `requirements.txt`, so nothing is skipped. See [`requirements/README.md`](requirements/README.md) for details.

### Run the checks

```bash
ruff check .
ruff format --check .
pytest
```

### Run the baseline sweep

A quick smoke run (3 small scenarios, a few seconds):

```bash
python scripts/run_baseline_sweep.py --config configs/sweeps/smoke.yaml
```

The full baseline: repair-group sizes 2, 4, 8, 16 and 32 against time budgets of 1, 5, 10, 30 and 60 seconds, over 50 scenarios with 40 trains each:

```bash
python scripts/run_baseline_sweep.py --config configs/sweeps/baseline.yaml --workers 4
```

Each scenario takes about 5 minutes of computation (one 60-second run per group size), so 50 scenarios take about 4 hours on one worker, or about 1 hour with 4. Use at most one worker per physical CPU core, so the runs do not slow each other down and distort the time budgets. Results go to `results/<config name>/`:

| File | Contents |
|---|---|
| `results.csv` | One row per scenario, group size and time budget: initial delay, total delay, delay reduction |
| `summary.csv` | Mean, standard deviation and standard error per group size and budget |
| `anytime_curves.csv` | Every improvement of every run (time, iteration, total delay) |
| `sweep.png` | Delay against time budget, and the mean anytime curve per group size |
| `run_info.json` | Resolved config, software versions and machine details |

Options such as `--num-scenarios`, `--group-sizes`, `--budgets` and `--output` override the config file; run with `--help` for the list.

### Build the C++ core on its own

pip builds the core automatically. To build it standalone with CMake, see [`cpp/README.md`](cpp/README.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the development workflow, coding conventions and how to add third-party code.

## License and acknowledgements

### License

The code written for this project is released under the [MIT License](LICENSE).

This project builds on third-party software that keeps its own license. In particular, **MAPF-LNS and MAPF-LNS2 are released under the USC Research License, which allows educational, research and non-profit use only.** They are included as unmodified git submodules, pinned to a commit, under [`third_party/`](third_party/README.md), so their original license and copyright notice stay intact. Any use of this project together with those components is limited to non-commercial purposes.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for every third-party component, its license and how it is used.

### Acknowledgements and citations

This work builds on the following research and software. If you use this project, please also cite the original work.

- J. Li, Z. Chen, D. Harabor, P. J. Stuckey and S. Koenig. *Anytime Multi-Agent Path Finding via Large Neighborhood Search.* In Proceedings of IJCAI, 2021. Code: [Jiaoyang-Li/MAPF-LNS](https://github.com/Jiaoyang-Li/MAPF-LNS)
- J. Li, Z. Chen, Y. Zheng, S.-H. Chan, D. Harabor, P. J. Stuckey, H. Ma and S. Koenig. *Scalable Rail Planning and Replanning: Winning the 2020 Flatland Challenge.* In Proceedings of ICAPS, 2021. Code: [Jiaoyang-Li/Flatland](https://github.com/Jiaoyang-Li/Flatland/tree/Flatland2020_solution). The replanner in `cpp/` follows the approach described in this paper (prioritized planning, MAPF-LNS, and delay propagation after malfunctions) but is an independent implementation; no code is copied from it.
- H. Ma, T. K. S. Kumar and S. Koenig. *Multi-Agent Path Finding with Delay Probabilities.* In Proceedings of AAAI, 2017. Source of the minimum communication policy used for delay propagation.
- J. Li, Z. Chen, D. Harabor, P. J. Stuckey and S. Koenig. *MAPF-LNS2: Fast Repairing for Multi-Agent Path Finding via Large Neighborhood Search.* In Proceedings of AAAI, 2022. Code: [Jiaoyang-Li/MAPF-LNS2](https://github.com/Jiaoyang-Li/MAPF-LNS2)
- J. Tan, Y. Luo, J. Li and H. Ma. *Benchmarking Large Neighborhood Search for Multi-Agent Path Finding.* In Proceedings of SoCS, 2025. [arXiv:2407.09451](https://arxiv.org/abs/2407.09451). Cited as related work only; no code is used.
- S. Mohanty et al. *Flatland-RL: Multi-Agent Reinforcement Learning on Trains.* arXiv:2012.05893, 2020. Code: [flatland-association/flatland-rl](https://github.com/flatland-association/flatland-rl) (MIT)
