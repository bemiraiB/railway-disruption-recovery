# Run the parity check

The parity check runs our C++ engine and the authors' reference MAPF-LNS program
(Li et al., IJCAI 2021) on the same MovingAI benchmark instances, with the same settings
and several seeds, and tells you whether the two give the same results. Run it again
whenever you change the LNS engine.

## 1. Get the benchmark files

Download the maps and the "random" scenarios from the
[MovingAI MAPF benchmark](https://movingai.com/benchmarks/mapf/index.html) and unzip them
into one folder:

```bash
mkdir -p ~/mapf-bench && cd ~/mapf-bench
curl -LO https://movingai.com/benchmarks/mapf/mapf-map.zip
curl -LO https://movingai.com/benchmarks/mapf/mapf-scen-random.zip
unzip -d maps mapf-map.zip && unzip -d scen mapf-scen-random.zip
```

The folder then holds `maps/<name>.map` and `scen/scen-random/<name>-random-<i>.scen`.

## 2. Build the reference program locally

The reference program is in the `third_party/mapf_lns` submodule. It is under the USC
Research License (non-commercial), so build it **outside this repository** and never commit
the build or a copy of its source. It needs Boost (`program_options`, `heap`, `tokenizer`,
`unordered`) and Eigen 3.

The reference program always seeds its random generator with 0. To run several seeds,
build from a copy whose `src/driver.cpp` reads the seed from an environment variable,
for example by replacing `srand(0);` with
`srand(getenv("LNS_SEED") ? atoi(getenv("LNS_SEED")) : 0);`. The parity runner sets
`LNS_SEED` for every run.

=== "Linux"

    ```bash
    cp -r third_party/mapf_lns ~/mapf-lns-ref && cd ~/mapf-lns-ref
    # apply the seed change above to src/driver.cpp
    cmake -DCMAKE_BUILD_TYPE=Release . && make -j
    ```

=== "Windows (MSVC)"

    Build Boost and Eigen with CMake first. MSVC also needs a forced-include header that
    includes `<string>`, `<numeric>`, `<ciso646>` and then `#undef _MT` (the PIBT code
    uses `_MT` as a parameter name), and the flags `/EHsc /permissive- /bigobj`.

## 3. Run

```bash
export PARITY_DATA_DIR=~/mapf-bench
export PARITY_REFERENCE_BIN=~/mapf-lns-ref/lns
python scripts/run_parity.py --config configs/parity/paper_maps.yaml \
    --out results/parity/paper_maps --workers 8
```

`configs/parity/paper_maps.yaml` uses four maps from the paper, eight scenarios each, three
seeds, neighbourhood size 8 and the paper's 60 s limit: 192 runs, about 26 minutes on
8 cores. Both programs use prioritized planning for the first plan and for the repairs,
and adaptive LNS.

To reproduce the paper's Table 4 exactly, use `configs/parity/paper_table4.yaml` instead.
It has 28 rows with the paper's neighbourhood size and first-plan solver per row, all 25
scenarios and one run per instance: 1,400 runs, about 2 hours on 12 cores. Keep the machine
awake for the whole run, because a run that is in progress while the machine sleeps gets
broken timing. Runs that find no first plan are recorded with `success = 0`. The command
also writes `paper_comparison.csv`, which puts the paper's numbers next to both programs'
numbers.

That config sets `ours_init: same`: our engine starts from the original code's first-plan
solver for the row (EECBS, PPS or PP), then runs its own repair loop. This needs the optional
`_mapf_lns` module, which compiles the original solvers from the submodule into the package.
Its license allows only educational, research and non-profit use, so it is off by default:

```bash
CMAKE_PREFIX_PATH="<boost>;<eigen>" pip install -e . -Ccmake.define.RAIL_WITH_MAPF_LNS=ON
```

Without it, set `ours_init: PP` or `ours_init: PPS` to use our engine's own first-plan
solvers.

Re-analyse an earlier run without running it again:

```bash
python scripts/run_parity.py --config configs/parity/paper_maps.yaml \
    --out results/parity/paper_maps --analyse-only
```

## 4. Read the result

The output folder holds `runs.csv`, `curves.csv`, `checkpoints.csv`, `summary.csv` and
`parity.png`. The command prints one line per map:

| Column | Meaning |
|---|---|
| `matched_iterations` | the fewest LNS iterations any run of this map reached |
| `*_delay_matched` | mean sum of delays after that many iterations |
| `delay_matched_verdict` | the **parity test**: `match` when the 95 % bootstrap interval of the relative difference lies within ±5 % |
| `*_final_delay`, `final_delay_verdict` | the same at the end of the time limit, where speed counts too |

The iteration-matched test compares the algorithms; the end-of-time comparison also
includes how fast each implementation runs. See
[Matching the original MAPF-LNS](../explanation/mapf-lns-parity.md) for what was compared
and the latest result.
