# Source of the demo page

A browser page in which one stops a train on the Dhaulpur to Jhansi line and compares plans. Everything runs in the
visitor's browser; there is no server. [Checks and findings](../../docs/results/2026-12-27-demo/index.md).

| Path | What it is |
|---|---|
| `page/` | the page: `app.js` (story, controls), `engine.js` (builds the problem, checks every plan), `line.js` (where trains are), `draw.js` (map and train graph), `worker.js` (runs a solver) |
| `page-v1/` | first version, 26 December; it needs `engine.js`, `worker.js`, `line.json` and the solvers from `page/` |
| `source/controller.cpp` | the model of the controller's rules with two changes: order of entry from a file, and trains already on the line can move up the list |
| `source/mkline.py` | makes `line.json` |
| `source/pack.py` | packs `page/` into one HTML file that opens by double click |
| `source/many.js`, `pychk.py`, `cand.js`, `pub.js` | the checks on random breakdowns |
| `source/ctlpatch.py`, `shot2.js` | the script that changed the controller model, and screenshots |

## It does not run from this repository alone

Three files are missing in `page/`:

*   **`line.json`** (stations, tracks and 188 trains) is left out, because it is made from third-party data: the
    [datameet](https://github.com/datameet/railways) timetable and tracks © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL). `source/mkline.py` makes it from
    the Indian line files, which are [not published](../../docs/explanation/data-and-licences.md) either.
*   **`solve.js` and `controller.js`** are compiled. `solve.js` is the unchanged solver of `solvers/displib/`, built there with Emscripten:

    ```bash
    em++ -O3 -std=c++20 -fexceptions cpp/*.cpp -sMODULARIZE -sEXPORT_NAME=Solve -sALLOW_MEMORY_GROWTH \
      -sSINGLE_FILE -sINVOKE_RUN=0 -sEXPORTED_RUNTIME_METHODS=FS,callMain -sENVIRONMENT=web,worker,node -o solve.js
    ```

    `controller.js` is built the same way with `-sEXPORT_NAME=Controller`, from `source/controller.cpp` in place of `main.cpp`.

Two things were removed from the pages before they were added here: a search description and the hook of the preview tool that
showed them. The files are otherwise as they ran.
