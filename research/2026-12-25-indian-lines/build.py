"""Build DISPLIB cases of Indian lines. Usage: build.py OUT LINE ...   (all assumptions are in this file)

REAL: stations and passenger times (public 2016 timetable), track counts at stations (OpenStreetMap),
trains per day (official capacity statements). ASSUMED: goods train times, 7 % running-time margin,
loops usable in both directions, every station a block post on double lines.
"""
import collections, json, math, pathlib, pickle, random, statistics, sys

TT, ST = pickle.load(open("/tmp/w/data/tt.pkl", "rb"))
TRACKS = json.load(open("/tmp/w/data/tracks.json"))
# line: (main lines, automatic signals, passenger trains a day each way, all trains a day each way).
# Passenger None: 0.75 x the trains in the timetable (many do not run daily; 0.61-0.91 where both are known).
LINES = {
    "MGS_NYN": (2, 1, 61.3, 92.3), "ALD_CNB": (2, 1, 59.4, 72.2), "TDL_PNK": (2, 1, 77.0, 88.0),
    "IGP_MMR": (2, 0, None, 67.3), "ET_AMLA": (2, 0, None, 53.5), "KGP_BHC": (2, 0, None, 71.5),
    "WADI_RC": (2, 0, None, 40.2), "DHO_JHS": (2, 1, None, 94.1), "JHS_BINA": (2, 0, None, 97.0),
    "GKP_CPR": (2, 0, None, 48.0), "BTE_BKI": (1, 0, 10.4, 21.7), "BXN_IDH": (1, 0, 5.7, 17.7),
    "AWR_MTJ": (1, 0, 4.7, 8.0), "DKJ_YP": (2, 0, None, 77.3), "NGP_TMR": (2, 1, None, 95.0)}
MARGIN, GOODS_KMH, BLOCK_KM, PASS_S = 0.93, 50.0, 2.0, 30


def km(a, b):
    p = math.pi / 180
    x = math.sin((b[1] - a[1]) * p / 2) ** 2 + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(x)) * 1.02


def build(name):
    mains, auto, per_day, total = LINES[name]
    rng = random.Random(f"india/{name}")
    rows = TRACKS[name]
    codes = [r[0] for r in rows]
    between = [sorted(r[3])[len(r[3]) // 2] if r[3] else mains for r in rows]
    loops = {}
    for i, r in enumerate(rows):
        # Parallel tracks that go on to the next station (new lines, freight corridor) are not loops.
        through = min(between[max(0, i - 1)], between[min(i, len(rows) - 2)])
        loops[r[0]] = min(6, max(0, (r[2] or 0) - max(mains, through)))
    hop = [km(ST[a][1], ST[b][1]) for a, b in zip(codes, codes[1:])]
    trains = []  # (number, direction, {station: (arrival, departure)})
    for number, stops in TT.items():
        c = [s[0] for s in stops]
        if codes[0] not in c or codes[-1] not in c: continue
        i, j = c.index(codes[0]), c.index(codes[-1])
        part = stops[min(i, j):max(i, j) + 1]
        times = {s[0]: (s[1], s[2]) for s in part}
        if sum(x in times for x in codes) < 0.9 * len(codes): continue
        if any(b[1] < a[2] for a, b in zip(part, part[1:])): continue
        trains.append((number, int(i > j), times))
    # Mean running time per hop over all trains (removes the rounding to minutes).
    base = []
    for k, (a, b) in enumerate(zip(codes, codes[1:])):
        v = [t[2][y][0] - t[2][x][1] for t in trains for x, y in [(a, b) if not t[1] else (b, a)] if x in t[2] and y in t[2]]
        base.append(max(60.0, statistics.mean(v), hop[k] / 130 * 3600))
    chosen = []
    for d in (0, 1):
        pool = sorted(t for t in trains if t[1] == d)
        want = min(len(pool), round(per_day if per_day else 0.75 * len(pool)))
        chosen += [(n, d, t, False) for n, d, t in rng.sample(pool, want)]
        for g in range(max(0, round(total) - want)):
            chosen.append((f"G{d}{g:02}", d, {"start": rng.randrange(86400)}, True))
    # Track pieces, as names. Single lines: only stations with a loop split the line.
    keep = [0] + [i for i in range(1, len(codes) - 1) if mains > 1 or loops[codes[i]]] + [len(codes) - 1]
    case = {"trains": [], "objective": []}
    info = []
    for number, d, times, goods in chosen:
        order = keep if not d else keep[::-1]
        ops = []
        def add(lb, dur, res): ops.append({"start_lb": int(lb), "min_duration": int(round(dur)), "successors": [], **({"resources": [{"resource": res}]} if res else {})}); return len(ops) - 1
        if goods: enter = times["start"]
        else:
            enter = times[codes[order[0]]][1] % 86400
            shift = enter - times[codes[order[0]]][1]
            run = sum(times[y][0] - times[x][1] for x, y in zip([c for c in (codes if not d else codes[::-1]) if c in times], [c for c in (codes if not d else codes[::-1]) if c in times][1:]))
            factor = max(0.6, run / sum(base)) * MARGIN
        entry = add(0, 0, None); last = [entry]; free = enter
        for a, b in zip(order, order[1:]):
            lo, hi = min(a, b), max(a, b)
            if goods: t = sum(hop[lo:hi]) / GOODS_KMH * 3600
            else:
                t = sum(base[lo:hi]) * factor
                for h in range(lo + 1, hi):  # stops at halts inside a single-line section
                    if codes[h] in times: t += min(120, times[codes[h]][1] - times[codes[h]][0])
            pieces = max(1, round(sum(hop[lo:hi]) / BLOCK_KM)) if auto else 1
            for p in range(pieces if d == 0 else pieces):
                q = p if not d else pieces - 1 - p
                o = add(enter if a == order[0] and p == 0 else 0, t / pieces, f"{codes[lo]}-{codes[hi]}" + (f".{d}" if mains > 1 else "") + f".{q}")
                for l in last: ops[l]["successors"].append(o)
                last = [o]
            free += t
            if b == order[-1]: break
            s = codes[b]
            lb = 0; dwell = PASS_S; stop = 0
            if not goods and s in times:
                stop = times[s][1] - times[s][0]
                if stop >= 60: dwell = max(min(stop, 120), 0.5 * stop); lb = times[s][1] + shift
            ways = [f"{s}.main{d if mains > 1 else ''}"] + [f"{s}.loop{x}" for x in range(loops[s])]
            now = []
            for w in ways:
                o = add(0, dwell, w)
                for l in last: ops[l]["successors"].append(o)
                now.append(o)
            if lb:  # a passenger train does not leave before its public time: the wait is on the platform track
                now2 = []
                for o, w in zip(now, ways):
                    ops[o]["min_duration"] = 0 if False else int(dwell)
                    ops[o]["leave"] = int(lb)
                now2 = now
            last = now; free = max(free + dwell, lb)
        out = add(0, 0, None)
        for l in last: ops[l]["successors"].append(out)
        # leaving time = earliest start of the next piece of track
        for o in ops:
            lv = o.pop("leave", None)
            if lv:
                for n in o["successors"]: ops[n]["start_lb"] = max(ops[n]["start_lb"], lv)
        public = int(free) if goods else times[codes[order[-1]]][0] + shift
        case["objective"].append({"type": "op_delay", "train": len(case["trains"]), "operation": out, "threshold": int(max(public, free)), "coeff": 1})
        case["trains"].append(ops)
        info.append({"number": number, "direction": d, "goods": goods, "enter": enter, "public_exit": public, "entry_station": codes[order[0]]})
    stats = {"km": round(sum(hop)), "stations": len(codes), "with_loops": sum(loops[c] > 0 for c in codes[1:-1]), "loops": loops,
             "passenger": sum(not c[3] for c in chosen), "goods": sum(c[3] for c in chosen), "ops": sum(map(len, case["trains"])),
             "tracks": len({r["resource"] for t in case["trains"] for o in t for r in o.get("resources", [])})}
    return case, info, stats


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or LINES:
        case, info, stats = build(n)
        (out / f"{n}.json").write_text(json.dumps(case)); (out / f"{n}.info").write_text(json.dumps({"trains": info, **stats}))
        print(n, {k: v for k, v in stats.items() if k != "loops"}, "km per loop station", round(stats["km"] / max(1, stats["with_loops"]), 1))
