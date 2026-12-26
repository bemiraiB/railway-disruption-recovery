# Why two files differ from the frozen list

Checked on 26 December 2026. Times are in IST, 25 December.

`frozen.sha256` was written at 21:40:08. Two simulator files were edited at 21:40:31, before the simulator runs, which
started at 22:29. The edits were not recorded in the results at the time.

| File | Edit | Effect |
|---|---|---|
| `src/rail_recovery/experiments/recovery/config.py` | `handover: null` in a test plan now means "no train-order search"; before, it switched the standard search on | without it, the version "no order search" (`old_sprint`) would have been the same method as `sprint` |
| `src/rail_recovery/core/recovery.py` | one comment line added | none |

*   **The edits are exactly these.** Undoing them gives back both frozen hashes. In `config.py` the frozen code was:

    ```python
    if "handover" in options:
        options["handover"] = HandoverSettings(**(options["handover"] or {}))
    ```

*   **All simulator results come from the edited files**, and the runs agree: `old_sprint` never handed over (0 of 87 runs), the
    other three methods always did (87 of 87 each).
*   **The railway results are not affected.** They come from the [DISPLIB solver](../../design/displib-solver.md), whose files
    match the frozen hashes.

## Hashes of the two files as used

```
d2a7db8cf2c03e8af6bb2d0b68205440e460e41c15d50f4d99039a85fdb1b0e5  src/rail_recovery/core/recovery.py
c06e40c4759565cbff29b07edaab1c198d57bd67c4dc6b4537c0ec73f69c8dd1  src/rail_recovery/experiments/recovery/config.py
```

These are the versions in the commit "Hand over from safe-mix to the train-order search in the simulator". In `config.py`
the example in the header was reworded on 26 December for the documentation site, so the current file has another hash; its code is the same.

## The missing map

Map 8810 with 200 trains could not be prepared: one train had no route to its station. No method ran on it, and it was not
replaced. The 200-train figures therefore use 14 maps, not the 15 of the [pass rule](pass-rule.md).
