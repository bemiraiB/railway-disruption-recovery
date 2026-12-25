"""Build DISPLIB cases of Indian NETWORKS with junctions. Usage: network.py OUT MARGIN GOODS_KMH NAME ...
REAL: stations, routes and times of passenger trains (public 2016 timetable), parallel tracks (OpenStreetMap).
ASSUMED: goods trains follow the passenger routes, 0.39 per passenger train (ratio on the 6 lines where both are published);
at a junction all tracks serve all trains, and each line end there has one crossing that a train closes for 90 s;
automatic signals (2 km blocks) where more than 60 trains a day run one way; other assumptions as in build.py."""
import collections, json, math, pathlib, pickle, random, statistics, sys
sys.path.insert(0, "/tmp/w/scripts")
from osm import station_tracks, between_tracks
TT, ST = pickle.load(open("/tmp/w/data/tt.pkl", "rb"))
NETS = {  # gateway pairs whose connecting lines form the network
    "ITARSI": [("BPL", "ET"), ("ET", "AMLA"), ("ET", "PPI"), ("ET", "HD")],
    "KAZIPET": [("PDPL", "KZJ"), ("PDPL", "WL"), ("KZJ", "DKJ"), ("DKJ", "YP"), ("KZJ", "BG")],
    "KGP": [("KGP", "BLS"), ("KGP", "JGM"), ("KGP", "MDN"), ("KGP", "PKU")],
    "JHANSI": [("GWL", "JHS"), ("JHS", "LAR"), ("JHS", "ORAI"), ("JHS", "MRPR")],
    "AGRA": [("KSV", "MTJ"), ("MTJ", "AGC"), ("AGC", "DHO"), ("AWR", "MTJ"), ("MTJ", "BXN"), ("AF", "BKI"), ("AH", "MTJ")],
    "PRYJ": [("FTP", "ALD"), ("ALD", "NYN"), ("NYN", "MZP"), ("NYN", "MKP"), ("ALD", "PLP"), ("ALD", "JNH")],
}
PASS_S, BLOCK_KM, THROAT_S = 30, 2.0, 90
def km(a, b):
    p = math.pi / 180
    x = math.sin((b[1] - a[1]) * p / 2) ** 2 + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(x)) * 1.02
def best_path(a, b):
    c = collections.Counter()
    for o in TT.values():
        s = [x[0] for x in o]
        if a in s and b in s:
            i, j = s.index(a), s.index(b); q = s[min(i, j):max(i, j) + 1]; c[tuple(q if i < j else q[::-1])] += 1
    if not c: return []
    return [x for x in max(c.items(), key=lambda z: z[1])[0] if ST.get(x, (0, None))[1]]
def build(name, margin, goods_kmh, seed="net"):
    rng = random.Random(f"india/{seed}/{name}")
    edges = {}; near = collections.defaultdict(set)
    for a, b in NETS[name]:
        q = best_path(a, b)
        if a != b and not q: print("  no trains between", a, b)
        for x, y in zip(q, q[1:]): edges[frozenset((x, y))] = km(ST[x][1], ST[y][1]); near[x].add(y); near[y].add(x)
    trains = []
    for number, stops in TT.items():
        run = []
        for s in [x for x in stops if x[0] in near]:
            if run and frozenset((run[-1][0], s[0])) not in edges or run and s[0] in [r[0] for r in run]:
                if len(run) >= 4: break
                run = []
            run.append(s)
        if len(run) >= 4 and all(b[1] >= a[2] for a, b in zip(run, run[1:])): trains.append((number, run))
    hop = collections.defaultdict(list); flow = collections.Counter()
    for _, r in trains:
        for x, y in zip(r, r[1:]): hop[x[0], y[0]].append(y[1] - x[2]); flow[x[0], y[0]] += 1
    used = {frozenset(k) for k in flow}
    near = {s: {t for t in near[s] if frozenset((s, t)) in used} for s in near}
    base = {k: max(60.0, statistics.mean(v), edges[frozenset(k)] / 130 * 3600) for k, v in hop.items()}
    mains = {e: 2 if between_tracks(*[ST[x][1] for x in e]) >= 2 else 1 for e in used}
    third = {e for e in used if between_tracks(*[ST[x][1] for x in e]) >= 3}  # usable in both directions
    junction = {s for s in near if len(near[s]) >= 3}
    tracks = {}
    for s in near:
        n, thr = station_tracks(ST[s][1]), max([between_tracks(ST[s][1], ST[t][1]) for t in near[s]] or [1])
        m = max([mains[frozenset((s, t))] for t in near[s]] or [1])
        tracks[s] = (min(10, max(4, n)), 0) if s in junction else (m, min(6, max(0, n - max(m, thr))))
    # On a single line only stations with a side track (or a junction, or a change to double track) split it.
    def split(s): return s in junction or tracks[s][1] > 0 or any(mains[frozenset((s, t))] == 2 for t in near[s])
    share = {"AGRA": 0.64}.get(name, 0.75)  # published for Agra division; 0.75 as on the lines
    chosen = [(n, r, False) for n, r in rng.sample(sorted(trains), round(share * len(trains)))]
    passengers = len(chosen)
    for g in range(round(0.39 * passengers)):
        r = rng.choice([c for c in chosen if not c[2]])[1]; chosen.append((f"G{g:03}", [(s[0], 0, 0) for s in r], True))
    case = {"trains": [], "objective": []}; info = []
    for number, r, goods in chosen:
        ops = []
        def add(lb, dur, res): ops.append({"start_lb": int(lb), "min_duration": int(round(dur)), "successors": [], **({"resources": [{"resource": res}]} if res else {})}); return len(ops) - 1
        def chain(last, new):
            for l in last:
                for o in new: ops[l]["successors"].append(o)
            return new
        enter = rng.randrange(86400) if goods else r[0][2] % 86400
        shift = 0 if goods else enter - r[0][2]
        plain = sum(base[x[0], y[0]] for x, y in zip(r, r[1:]))
        factor = 1 if goods else max(0.6, sum(y[1] - x[2] for x, y in zip(r, r[1:])) / plain) * margin
        last = [add(0, 0, None)]; free = enter; i = 0; first = True
        while i < len(r) - 1:
            j = i + 1; e = frozenset((r[i][0], r[j][0])); m = mains[e]
            t = edges[e] / goods_kmh * 3600 if goods else base[r[i][0], r[j][0]] * factor
            length = edges[e]
            while m == 1 and j < len(r) - 1 and not split(r[j][0]):
                if not goods: t += min(120, r[j][2] - r[j][1])
                e2 = frozenset((r[j][0], r[j + 1][0]))
                if mains[e2] != 1: break
                t += edges[e2] / goods_kmh * 3600 if goods else base[r[j][0], r[j + 1][0]] * factor
                length += edges[e2]; j += 1
            x, y = r[i][0], r[j][0]; lo, hi = sorted((x, y)); key = f"{lo}-{hi}"
            pieces = max(1, round(length / BLOCK_KM)) if m == 2 and flow[r[i][0], r[i + 1][0]] * 0.75 * 1.39 > 60 else 1
            if x in junction:
                last = chain(last, [add(enter if first else 0, THROAT_S, f"{x}.end.{r[i + 1][0]}")]); first = False; free += THROAT_S
            ends = []; start = last
            for side in [f".{int(x != lo)}" if m == 2 else ""] + ([".third"] if m == 2 and e in third else []):
                last = start; f1 = first
                for p in range(pieces):
                    q = p if x == lo else pieces - 1 - p
                    last = chain(last, [add(enter if f1 else 0, t / pieces, key + side + f".{q}")]); f1 = False
                ends += last
            last = ends; first = False
            free += t
            if y in junction and j < len(r) - 1:
                last = chain(last, [add(0, THROAT_S, f"{y}.end.{r[j - 1][0]}")]); free += THROAT_S
            if j < len(r) - 1:
                stop = 0 if goods else r[j][2] - r[j][1]; dwell = PASS_S; lb = 0
                if stop >= 60: dwell = max(min(stop, 120), 0.5 * stop); lb = r[j][2] + shift
                n, side = tracks[y]
                if y in junction: ways = [f"{y}.t{k}" for k in range(n)]
                else: ways = [f"{y}.main{int(x != lo) if n > 1 else ''}"] + [f"{y}.side{k}" for k in range(side)]
                now = chain(last, [add(0, dwell, w) for w in ways])
                for o in now: ops[o]["leave"] = int(lb)
                last = now; free = max(free + dwell, lb)
            i = j
        out = add(0, 0, None); chain(last, [out])
        for o in ops:
            lv = o.pop("leave", 0)
            for n in o["successors"]: ops[n]["start_lb"] = max(ops[n]["start_lb"], lv)
        public = int(free) if goods else r[-1][1] + shift
        case["objective"].append({"type": "op_delay", "train": len(case["trains"]), "operation": out, "threshold": int(max(public, free)), "coeff": 1})
        case["trains"].append(ops)
        info.append({"number": number, "goods": goods, "enter": enter, "public_exit": public, "entry_station": r[0][0], "path": [s[0] for s in r]})
    stats = {"km": round(sum(edges[e] for e in used)), "single_km": round(sum(edges[e] for e in used if mains[e] == 1)), "stations": len(near), "junctions": sorted(junction), "third_line_km": round(sum(edges[e] for e in third)),
             "passenger": passengers, "goods": len(chosen) - passengers, "ops": sum(map(len, case["trains"])), "tracks": len({q["resource"] for t in case["trains"] for o in t for q in o.get("resources", [])})}
    return case, info, stats
if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[4:] or NETS:
        case, info, stats = build(n, float(sys.argv[2]), float(sys.argv[3]))
        (out / f"{n}.json").write_text(json.dumps(case)); (out / f"{n}.info").write_text(json.dumps({"trains": info, **stats})); print(n, stats, flush=True)
