# Scripts

Command-line entry points. Scripts stay thin: they parse arguments, load a config from `configs/` and call into the `rail_recovery` package.

| Script | Purpose |
|---|---|
| `run_baseline_sweep.py` | Sweep repair-group sizes and time budgets for the fixed-policy baseline; writes CSV tables and a figure |
| `run_parity.py` | Run the original MAPF-LNS program and our engine on the same MovingAI benchmarks and compare them (see `docs/how-to/run-the-parity-check.md`) |
| `compute_lower_bound.py` | Delay of every train planned alone on the network (lower bound on total delay) |
| `run_portfolio_test.py` | k simultaneous size-16 runs per scenario (equal-CPU portfolio test) |
| `analyse_headroom.py` | Pre-registered analysis of the headroom check (seed sweep, bound, portfolio) |
| `run_pricing_check.py` | Compare adaptive resource pricing (MAPF-ARP) with MAPF-LNS on large train scenarios: `prepare`, `run`, `analyse` |

```bash
python scripts/run_baseline_sweep.py --config configs/sweeps/smoke.yaml
python scripts/run_baseline_sweep.py --config configs/sweeps/baseline.yaml --workers 4
```

After installation the same command is also available as `rail-recovery-sweep`.

Planned:

| Script | Purpose |
|---|---|
| `train_controller.py` | Train the budget-conditioned controller |
| `evaluate.py` | Run the controller and baselines across budgets and scenarios |
