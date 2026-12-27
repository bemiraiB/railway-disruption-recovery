# Data and licences

What the tests used, where it comes from and why some of it is not in this repository. Software is covered in
`THIRD_PARTY_NOTICES.md`.

| Source | Used for | Terms | In this repository |
|---|---|---|---|
| [Flatland 3](https://github.com/flatland-association/flatland-rl) networks | simulator tests | MIT | configs and seeds; no saved problems |
| [MovingAI](https://movingai.com/benchmarks/mapf/index.html) MAPF maps | parity, Table 4 | downloaded by the user | no |
| [DISPLIB](https://displib.github.io/) cases | tests 10, 11, 15, 17, 20, 23, 24 | no licence found on the site | no; only our run tables, plans and the published best scores |
| [datameet/railways](https://github.com/datameet/railways) stations and passenger times | Indian lines, demo | see the source | no |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) tracks, through Overture Maps | Indian lines, demo | ODbL, © OpenStreetMap contributors | no |
| [railpulse](https://github.com/govinduaruna/railpulse) delays, from etrain.info | entry delays on Indian lines | personal, non-commercial use | no |
| [September 2024 arrival records](https://github.com/KoyenaChowdhury/RSTGCN) | looked at, for a later test | none stated | no |
| Official line capacity statements | trains per day | public documents | figures only |
| [OpenAlex](https://openalex.org/) | literature list of 20 December | CC0 | titles, years and DOIs |

## What is left out, and what that means

*   **Indian lines and their disrupted problems.** They contain third-party timetable and delay data.
*   **Saved simulator problems.** They are large Python pickle files. The configs and seeds are here, but timetables were improved for a fixed
    *time*, so another machine gets slightly different ones.
*   **The line data of the demo** (`line.json`) and the packed demo file that contains it. They hold the timetable and tracks of one line. The demo
    uses no delay records.
*   **Compiled programs.** They can be built from the sources.
*   **Search results of the novelty check.** Only the scripts are published.

The team keeps these files. The published run tables let a reader recompute the comparisons of those tests, but not
repeat the runs.

## Machines

Budgets are in seconds, so results depend on the machine. Each result page names it where it was recorded.
