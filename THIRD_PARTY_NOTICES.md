# Third-Party Notices

The MIT License in [`LICENSE`](LICENSE) covers only the code written by this project's authors. This project builds on, or plans to build on, the third-party software listed below. Each component remains under its own license, and nothing in this repository changes those terms.

| Component | Source | Pinned commit | License | How it is used here |
|---|---|---|---|---|
| MAPF-LNS | https://github.com/Jiaoyang-Li/MAPF-LNS | `95785de` | USC Research License (non-commercial); bundled PIBT/PPS code under MIT | Git submodule at `third_party/mapf_lns`; its MIT-licensed PPS code is adapted in `cpp/src/pps/`; optionally compiled unchanged into `_mapf_lns` (non-commercial) |
| MAPF-LNS2 | https://github.com/Jiaoyang-Li/MAPF-LNS2 | `1369823` | USC Research License (non-commercial); bundled PIBT code under MIT | Git submodule at `third_party/mapf_lns2` |
| Flatland 2020 solution | https://github.com/Jiaoyang-Li/Flatland (branch `Flatland2020_solution`) | `6667f18` | USC Research License (non-commercial) | Git submodule at `third_party/flatland_2020_solution`, for reference only; no code is used |
| Flatland | https://github.com/flatland-association/flatland-rl | `flatland-rl==3.0.15` | MIT | Python dependency |
| pybind11 | https://github.com/pybind/pybind11 | `pybind11>=3.0` | BSD-3-Clause | Build dependency for `cpp/` |
| mapf-lns-unified | https://github.com/ChristinaTan0704/mapf-lns-unified | `d8fab81` | No license file found | Submodule reference at `third_party/mapf_lns_unified`, not checked out by default; no code is used |

### Data that was used but is not included

The experiments also used DISPLIB cases, station data from datameet/railways, track data from OpenStreetMap contributors (ODbL, through Overture
Maps), delay data from railpulse and a set of arrival records of September 2024. None of this data is in the repository.
[`docs/explanation/data-and-licences.md`](docs/explanation/data-and-licences.md) lists each source and its terms.

### The solver in `solvers/displib/`

It was written for this project and is covered by the MIT License. It reimplements published methods (MAPF-LNS, MAPF-LNS2, PUSH, MAPF-ARP,
job-insertion order search) and contains no code of other teams. DISPLIB's own plan checker is not included.

### The replanner in `cpp/`

The C++ replanner in `cpp/` was written for this project and is covered by the MIT License, except the Push and Swap first-plan solver in `cpp/src/pps/` (see below). It implements methods described in published papers (prioritized planning, MAPF-LNS, and the minimum communication policy for delay propagation, as combined by the 2020 Flatland Challenge winners), but it contains no code under the USC Research License (MAPF-LNS, MAPF-LNS2 or the Flatland 2020 solution), so those terms do not apply to it.

Its MAPF-LNS mode (`SearchMode::kOriginal`: the agent-based, map-based and random neighbourhoods, adaptive LNS, strict acceptance) was re-implemented from the MAPF-LNS paper and from the observed behaviour of the reference program, without copying its source.

Its adaptive resource pricing (`cpp/src/pricing/`) implements the method of *Adaptive Resource Pricing for Multi-Agent Path Finding via Space-Time Resource Competition* (arXiv 2612.01756). It was written for this project from the paper and from reading the authors' program (https://github.com/YxuanwKeith/MAPF-ARP, commit `5af560e`; new files MIT, inherited MAPF-LNS2 files USC Research License), without copying its source.

### Push and Swap (`cpp/src/pps/`)

The Parallel Push and Swap first-plan solver in `cpp/src/pps/` and `cpp/include/rail_recovery/push_and_swap.hpp` is adapted from Keisuke Okumura's implementation in the `PIBT` folder of MAPF-LNS (`src/PIBT/pps.cpp`), which is released under the MIT License, separately from the rest of MAPF-LNS. It keeps that license:

Copyright 2019 Keisuke Okumura

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

### The optional `_mapf_lns` module (original first-plan solvers)

With `-Ccmake.define.RAIL_WITH_MAPF_LNS=ON` (off by default), the build also compiles the original MAPF-LNS sources from the `third_party/mapf_lns` submodule, unchanged, into a separate Python module, `rail_recovery._mapf_lns`, so our engine can start from their EECBS, PPS or PP first plan. Only the small wrapper in `cpp/mapf_lns_link/` is this project's own (MIT). The compiled module contains USC code, so **a build with this option on may be used only for educational, research and non-profit purposes**, the USC copyright notice and license in `third_party/mapf_lns/license.txt` must be kept with it, and it must not be distributed for commercial use. The default build does not include it.

### The parity check

`scripts/run_parity.py` compares our engine with the MAPF-LNS reference program. That program is **not** built, linked or shipped by this repository: each user builds it locally from the `third_party/mapf_lns` submodule, outside the repository (with a one-line local change so it accepts a random seed), and uses it only as a reference for research. Its USC Research License terms apply to that local build. The benchmark maps and scenarios come from the MovingAI MAPF benchmark (https://movingai.com/benchmarks/mapf/index.html) and are downloaded by the user; they are not included here.

---

## MAPF-LNS and MAPF-LNS2

Copyright © 2021 The University of Southern California. All Rights Reserved.

Both projects are released under the USC Research License, which permits use, copying, modification and distribution for educational, research and non-profit purposes, without fee, provided that the USC copyright notice and the license paragraphs appear in all copies. **Commercial use is not permitted** without a separate license from the USC Stevens Center for Innovation.

Obligations for this repository:

- MAPF-LNS and MAPF-LNS2 are included only as unmodified git submodules pinned to a commit, so each keeps its original `license.txt` and USC copyright notice.
- If any of their source code is ever copied or modified inside this repository, the full USC notice from their `license.txt` must be kept with that code.
- Any part of this project that depends on MAPF-LNS or MAPF-LNS2 is limited to non-commercial use by their license, even though the project's own code is MIT-licensed.

The full license text is in each project's `license.txt`.

### PIBT, PPS and winPIBT (inside MAPF-LNS2)

The rule-based solvers in `inc/PIBT` and `src/PIBT` of MAPF-LNS2 were taken from https://github.com/Kei18/pibt (v1.3), which is released under the MIT License. That code keeps its MIT terms.

## Flatland 2020 solution

Copyright © 2020 The University of Southern California. All Rights Reserved.

The winning solution to the NeurIPS 2020 Flatland Challenge, by the authors of MAPF-LNS, is released under the same USC Research License described above: educational, research and non-profit use only, with the USC notice kept in all copies. It is included as an unmodified submodule as a reference for coupling a C++ MAPF-LNS solver to Flatland, and the same obligations apply. It targets Flatland 2 and Boost.Python, so it is not built or linked; this project's replanner follows the approach described in its paper with independent code.

## Flatland

Copyright (c) 2019 SBB AG. Released under the MIT License. See https://github.com/flatland-association/flatland-rl/blob/main/LICENSE.

## pybind11

Copyright (c) 2016 Wenzel Jakob. Released under the BSD 3-Clause License. See https://github.com/pybind/pybind11/blob/master/LICENSE.

## mapf-lns-unified

No license file was found in this repository when it was reviewed (December 2026). Without a license, no rights to reuse its code are granted, so **this project does not copy, modify or redistribute any of its code**. The submodule entry records only a link and a commit, and it is set to `update = none` so it is not checked out by default. It is cited as related work only:

> J. Tan, Y. Luo, J. Li and H. Ma. *Benchmarking Large Neighborhood Search for Multi-Agent Path Finding.* SoCS 2025. arXiv:2407.09451.
