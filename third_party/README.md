# Third-party code

External projects this repository builds on, included as **git submodules pinned to a specific commit**. Nothing here is copied or modified. Each project keeps its own license, which is separate from the MIT License that covers this project's own code. See [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) for the full terms.

| Path | Upstream | Pinned commit | License | Role |
|---|---|---|---|---|
| `mapf_lns/` | [Jiaoyang-Li/MAPF-LNS](https://github.com/Jiaoyang-Li/MAPF-LNS) | `95785de` | USC Research License (non-commercial) | Anytime MAPF-LNS reference implementation; not built or linked by this repository. Users may build it locally, outside the repository, for the parity check (see `docs/how-to/run-the-parity-check.md`) |
| `mapf_lns2/` | [Jiaoyang-Li/MAPF-LNS2](https://github.com/Jiaoyang-Li/MAPF-LNS2) | `1369823` | USC Research License (non-commercial); PIBT code under MIT | LNS-based repair of colliding plans; reference only |
| `flatland_2020_solution/` | [Jiaoyang-Li/Flatland](https://github.com/Jiaoyang-Li/Flatland/tree/Flatland2020_solution), branch `Flatland2020_solution` | `6667f18` | USC Research License (non-commercial) | Reference for coupling a C++ MAPF-LNS solver to Flatland |
| `mapf_lns_unified/` | [ChristinaTan0704/mapf-lns-unified](https://github.com/ChristinaTan0704/mapf-lns-unified) | `d8fab81` | No license file found | Reference only; not checked out by default, and no code is used |

## Getting the submodules

Clone with the submodules:

```bash
git clone --recurse-submodules https://github.com/bemiraiB/railway-disruption-recovery.git
```

Or, in an existing clone:

```bash
git submodule update --init --recursive
```

`mapf_lns_unified` is set to `update = none`, so these commands skip it. It has no license, and some of its own nested submodules need SSH access. To look at it locally:

```bash
git -c submodule.third_party/mapf_lns_unified.update=checkout submodule update --init third_party/mapf_lns_unified
```

## Rules

- Add external code only as a submodule pinned to a commit, never as a copy.
- Do not edit files inside a submodule. Put changes in `cpp/` or `src/`, or in a clearly marked fork.
- Check the license before adding a submodule, and record it in `THIRD_PARTY_NOTICES.md` in the same change.
- Never use code from a repository that has no license.
