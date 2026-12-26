# Automated tests

Every automated test of the Python package and its C++ core, with the result of the run of
26 December 2026 (Windows 11, Python 3.11): **301 of 301 passed**. A test that runs with several inputs counts once per
input. The page is written by `tools/write_test_catalogue.py`; don't edit it by hand.

The [DISPLIB solver](../design/displib-solver.md#checks) has 12 more tests of its own, run by CI.
Experiments, which compare methods, are in the [register](../results/index.md).

## `tests/adapters/test_cpp_session.py`

Check that the adapter honours the `SearchSession` contract (limits, clone independence, status consistency) and that a controlled episode on a Flatland scenario runs and scores within its budget.

| Test | Result |
|---|---|
| iteration limit and status | 1 passed |
| clone is independent and deterministic | 1 passed |
| zero seconds runs nothing | 1 passed |
| controlled episode on flatland | 1 passed |
| per iteration limit is checked and kept by clones | 1 passed |

## `tests/adapters/test_flatland_integration.py`

Test end to end against Flatland 3: configs load, movement actions match, repaired plans run exactly, and the sweep writes its outputs.

| Test | Result |
|---|---|
| configs load | 1 passed |
| unknown config keys are rejected | 1 passed |
| movement actions match flatland | 1 passed |
| scenario generation is deterministic | 1 passed |
| repaired plan runs exactly in flatland | 6 passed |
| priced plan runs exactly in flatland | 2 passed |
| smoke sweep writes table and figure | 1 passed |

## `tests/adapters/test_mapf_lns_rules.py`

Check that the engine's MAPF-LNS mode keeps only strictly better plans, that every neighbourhood rule runs and the adaptive weights move, that the stay-at-target (classic MAPF) mode produces valid plans, and that the legacy mode is still the default nowhere but where it is asked for.

| Test | Result |
|---|---|
| grid is heading free | 1 passed |
| original mode keeps only strictly better plans | 5 passed |
| adaptive weights move and carry over | 1 passed |
| legacy mode accepts equal cost plans | 1 passed |
| solve movingai improves and reports lower bound | 1 passed |
| search settings default to mapf lns | 1 passed |
| push and swap builds a valid first plan | 1 passed |
| push and swap solves a corridor swap | 1 passed |
| a plan made elsewhere is checked and kept | 1 passed |
| solve movingai can start from push and swap | 1 passed |

## `tests/adapters/test_ordering.py`

Check that it finds the best order on a small track, that its running times and orders always equal a full recalculation, that plans stay valid and never get worse, and that a plan with a ring of trains is handled.

| Test | Result |
|---|---|
| head on trains pass in the loop | 1 passed |
| every move agrees with a full recalculation | 15 passed |
| it follows the prices within the time budget | 1 passed |
| a full ring of trains keeps its plan | 1 passed |
| bad settings are rejected | 5 passed |

## `tests/adapters/test_prices.py`

Check that prices follow the users of a resource, that inserting and erasing cancel out, that a head-on meeting is priced once per opposing train, and that the interval search finds the same lowest cost as the paper's step-by-step search.

| Test | Result |
|---|---|
| a free cell costs nothing and a used one the base price | 1 passed |
| swaps and shared cells are overloads | 1 passed |
| raised prices stay but only count while the resource is used | 1 passed |
| erasing an unknown path is an error | 1 passed |
| a robot at its target makes later visits an overload | 1 passed |
| a head on meeting is priced once when it starts | 1 passed |
| both searches find the same lowest cost for trains | 2 passed |
| both searches find the same lowest cost for robots | 2 passed |
| forbidding clashes gives the earliest free arrival | 1 passed |

## `tests/adapters/test_recovery.py`

Check that every method always returns a valid plan that is no worse than the safe plan: with one train or all trains broken down, with trains boxed in behind a breakdown, and with no time at all.

| Test | Result |
|---|---|
| trains boxed in behind a breakdown wait | 18 passed |
| a train goes round a breakdown | 5 passed |
| the guarantee holds for random breakdowns | 18 passed |
| repeated safe mix improves a plan | 1 passed |
| handover waits for a stall but keeps time for the order search | 2 passed |
| wrong handover settings are rejected | 4 passed |
| the same seed gives the same mix | 1 passed |
| lns can go on after switching the search | 1 passed |
| invalid requests are rejected | 1 passed |

## `tests/adapters/test_resource_pricing.py`

Check that trains and robots end in valid plans, that the published method runs without our additions, that every addition can be switched on alone, that a plan is only replaced by a better one, and that the clash repair turns an unfinished plan into a valid one.

| Test | Result |
|---|---|
| head on trains pass in the loop | 8 passed |
| every variant gives a valid and no worse plan | 7 passed |
| the clash repair solves what the prices left | 1 passed |
| robots that stay at their targets get a first plan | 2 passed |
| bad settings are rejected | 1 passed |

## `tests/adapters/test_session.py`

Check that the session reproduces the one-shot solver, that a clone continues exactly like the original, and that segment limits and error cases behave as the contracts page specifies.

| Test | Result |
|---|---|
| session matches one shot solve | 1 passed |
| clone continues like the original | 1 passed |
| segments respect their limits | 1 passed |
| longest route first runs | 1 passed |
| run before initialize and double initialize raise | 1 passed |

## `tests/adapters/test_solver.py`

Test the C++ planner through the one-shot solver on tiny hand-made networks.

| Test | Result |
|---|---|
| state encoding round trip | 1 passed |
| rail graph distances on corridor | 1 passed |
| single train takes the shortest path | 1 passed |
| following train is delayed not collided | 1 passed |
| head on trains cannot pass on a single track | 1 passed |
| delay propagation keeps order and adds breakdown delay | 1 passed |
| delay propagation moves a closed loop of trains together | 1 passed |
| lns never makes the plan worse | 30 passed |
| same seed gives the same result | 1 passed |
| search settings validation | 1 passed |

## `tests/core/test_controllers.py`

Check action choice per budget, schedule fitting and its JSON format, and the bandit's reproducibility and reward credit.

| Test | Result |
|---|---|
| budget table controller uses nearest budget | 1 passed |
| fit schedule improves and never gets worse | 1 passed |
| fit schedule keeps base on ties | 1 passed |
| schedule round trip | 1 passed |
| schedule rejects uneven lengths | 1 passed |
| bandit is reproducible and stays in space | 1 passed |
| bandit credits reward to the arm that ran | 1 passed |
| bandit two levels with several orders | 1 passed |
| segment reward guards zero time and delay | 1 passed |

## `tests/core/test_episode.py`

Check epoch boundaries, scoring at the budget, curve timing, skipped epochs, controller feedback and the feature vector's guards.

| Test | Result |
|---|---|
| episode scores at budget and respects epochs | 1 passed |
| controller epochs override config | 1 passed |
| setup time counts against budget | 1 passed |
| setup longer than budget gives nan | 1 passed |
| fixed controller runs one segment | 1 passed |
| tracker counts epochs without improvement | 1 passed |
| features first epoch and guards | 1 passed |
| features after a segment | 1 passed |
| episode config validation | 1 passed |

## `tests/core/test_metrics.py`

Check the incumbent lookup, delay at a budget and delay reduction.

| Test | Result |
|---|---|
| incumbent at budget | 1 passed |
| delay at budget is nan before first solution | 1 passed |
| delay reduction | 1 passed |

## `tests/core/test_model.py`

Check NumPy inference, save/load round trips, rejection of inconsistent files, and each fallback reason (schema, budget, feature range).

| Test | Result |
|---|---|
| cost model mlp applies relu and scaling | 1 passed |
| cost model rejects bad shapes | 1 passed |
| save load round trip | 2 passed |
| load rejects mismatched card | 1 passed |
| load rejects missing files | 1 passed |
| learned controller picks lowest cost | 1 passed |
| learned controller falls back outside budget range | 1 passed |
| learned controller falls back on feature range | 1 passed |
| learned controller falls back on schema mismatch | 1 passed |

## `tests/core/test_plan_check.py`

Check that a valid plan passes and that every kind of broken plan is caught, since the comparison of methods relies on this check.

| Test | Result |
|---|---|
| a valid plan passes | 1 passed |
| a broken plan is caught | 9 passed |
| trains that swap places are caught | 1 passed |

## `tests/core/test_recovery_core.py`

Check the pure functions the recovery test is built on.

| Test | Result |
|---|---|
| advance moves every train along its plan | 1 passed |
| break down stops only the trains hit | 1 passed |
| follow plan replaces the running plan | 1 passed |
| early trains do not cancel late ones | 1 passed |
| settings out of range are rejected | 10 passed |

## `tests/experiments/test_labels_training.py`

Check that rollouts leave the session untouched, that the teacher's tie rule favours the base action, that walks produce well-formed label rows, and that training selects, exports and reproduces a model.

| Test | Result |
|---|---|
| rollouts do not change the session | 1 passed |
| teacher prefers base within one standard error | 1 passed |
| walk rows have the label columns | 1 passed |
| teacher walk is not worse than base | 1 passed |
| training selects exports and reproduces | 1 passed |
| regret and offline policy regret | 1 passed |
| parallel helpers in process | 1 passed |

## `tests/experiments/test_parity_tables.py`

Check, without running any solver, that runs which found no plan are kept out of the averages but counted, that paired differences use only scenarios both programs solved, and that the paper comparison averages correctly.

| Test | Result |
|---|---|
| relative pairs only shared scenarios and handles zero | 1 passed |
| paper table counts failures and averages solved runs | 1 passed |
| a run that cannot start is recorded as failed | 1 passed |
| our first plan follows the row | 1 passed |

## `tests/experiments/test_pipeline_smoke.py`

Prove the whole controller pipeline runs on real Flatland scenarios and the C++ core, using the configs in `configs/pipeline/smoke` rewritten to a temporary folder (2 small scenarios, 0.2 s budgets).

| Test | Result |
|---|---|
| pipeline runs end to end | 1 passed |

## `tests/experiments/test_pricing_check.py`

Check that the committed method list loads, that a run writes a checked plan and is not repeated after a restart, and that the pass rule passes and fails when it should.

| Test | Result |
|---|---|
| the committed methods load | 1 passed |
| unknown options are rejected | 1 passed |
| runs are checked and not repeated | 1 passed |
| the rival is the better group size | 1 passed |
| the verdict follows the pass rule | 4 passed |

## `tests/experiments/test_recovery_check.py`

Check that the committed test plan loads, that breakdowns are the same for every method, that a run writes a checked plan and is not repeated, and that every pass rule passes and fails when it should.

| Test | Result |
|---|---|
| the handover can be switched on and off | 1 passed |
| the committed plan loads | 1 passed |
| unknown options are rejected | 2 passed |
| the timetable is valid and breakdowns repeat | 1 passed |
| runs are checked and not repeated | 1 passed |
| a clear win passes every rule | 1 passed |
| each rule can fail | 5 passed |
| one strong rival is enough to fail the main rule | 1 passed |
| prices stay only when they help | 1 passed |
| compare needs the same maps | 1 passed |

## `tests/experiments/test_stats.py`

Check seed averaging, the oracle, paired gains, the bootstrap bound, Holm correction and the per-budget Wilcoxon table on known numbers.

| Test | Result |
|---|---|
| seeds are averaged before comparison | 1 passed |
| oracle takes best fixed action per scenario | 1 passed |
| relative gain and pooling | 1 passed |
| two perfect plans have zero gain | 1 passed |
| bootstrap lower bound is below mean and reproducible | 1 passed |
| holm matches hand computation | 1 passed |
| wilcoxon table has holm column | 1 passed |

## `tests/experiments/test_tracking.py`

Check that parameters are flattened, that tracking can be switched off, and (when MLflow is installed) that a run is logged with its metrics and files.

| Test | Result |
|---|---|
| flatten nested config | 1 passed |
| switched off logs nothing | 1 passed |
| run is logged | 1 passed |

## `tests/test_architecture.py`

Enforce ADR-0002. `core` is pure Python and NumPy and must not import adapters, experiments, Flatland or the C++ module; `adapters` must not import experiments. A violation fails CI with the offending import.

| Test | Result |
|---|---|
| layer imports only downwards | 2 passed |
| no relative imports | 1 passed |

## `tests/test_golden.py`

Compare iteration-limited solver runs and seeded scenario generation against the digests recorded in `tests/data/golden.json`.

| Test | Result |
|---|---|
| solver runs match golden | 1 passed |
| scenarios match golden | 1 passed |

## `tests/test_smoke.py`

Check that the package and every subpackage import, and that Flatland runs if installed.

| Test | Result |
|---|---|
| package has version | 1 passed |
| subpackage imports | 6 passed |
| flatland environment resets | 1 passed |

## `tests/tools/test_catalogue.py`

Check that results are counted per test, that inputs of one test are added up, and that a failed test shows on the page and in the exit code.

| Test | Result |
|---|---|
| page counts inputs and reports failures | 1 passed |

## `tests/tools/test_checks.py`

Check that both tools flag violations, accept compliant files, honour their exemptions, and pass on the repository itself.

| Test | Result |
|---|---|
| length flags long files | 1 passed |
| length scope and exemptions | 1 passed |
| headers flag missing sections | 1 passed |
| headers exempt package markers | 1 passed |
| code kept as it ran is exempt | 1 passed |
| repository passes both checks | 1 passed |
