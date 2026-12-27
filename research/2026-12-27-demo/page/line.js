// line.js: the line, and where every train is at any second of a plan. No drawing here.
'use strict';
const HOUR = 3600;
const CLASS = ['', 'Rajdhani, Shatabdi, Duronto', 'Superfast, mail, express', 'Passenger', 'Goods'];
const WEIGHT = [0, 16, 8, 4, 1];
const clock = (t) => { const m = Math.floor(t / 60 + 1e-6); return `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
const num = (x) => Math.round(x).toLocaleString('en-IN');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const label = (t) => (t.cls === 4 ? `Goods train ${t.no.slice(1)}` : `${t.no} ${t.name}`.trim());

const Line = {
  load(data) {
    Object.assign(this, data);
    this.index = Object.fromEntries(data.stations.map((s, i) => [s[0], i]));
    this.km = data.stations.map((s) => s[2]);
    const pieces = {};
    const cut = data.tracks.map((t) => t.split('.'));
    for (const p of cut) if (p[0].includes('-')) { const k = p[0] + p[1]; pieces[k] = Math.max(pieces[k] || 0, +p[2] + 1); }
    // Every track: station or open line, how far along, and its lane (-1 and +1 are the two main tracks).
    this.place = cut.map((p) => {
      if (p[0].includes('-')) { const n = pieces[p[0] + p[1]]; return { i: this.index[p[0].split('-')[0]], from: +p[2] / n, to: (+p[2] + 1) / n, lane: +p[1] ? 1 : -1 }; }
      const loop = p[1].startsWith('loop'), n = +p[1].slice(4);
      return { i: this.index[p[0]], station: true, lane: loop ? (n % 2 ? 1 : -1) * (2 + (n >> 1)) : n ? 1 : -1 };
    });
    this.loops = data.stations.map((s, i) => [...new Set(this.place.filter((q) => q.station && q.i === i).map((q) => q.lane))].sort((a, b) => a - b));
    this.trains.forEach((t) => { t.base = this.trip(t, t.plan); });
  },
  // Pieces of a trip: {t0, t1, i, f0, f1, lane, station}. Between t0 and t1 the train goes from i+f0 to i+f1.
  trip(train, steps, stand) {
    const out = [];
    for (let k = 0; k + 1 < steps.length; ++k) {
      const [op, start] = steps[k], end = steps[k + 1][1], q = this.place[train.ops[op][2]];
      if (!q) continue;
      const f0 = q.station ? 0 : train.dir ? q.to : q.from, f1 = q.station ? 0 : train.dir ? q.from : q.to, run = train.ops[op][1];
      const add = (t0, t1, a, b) => { if (t1 > t0) out.push({ t0, t1, i: q.i, f0: a, f1: b, lane: q.lane, station: !!q.station }); };
      if (stand && start <= stand.at && stand.at < end) {
        const part = run ? Math.min(1, (stand.at - start) / run) : 1, f = f0 + (f1 - f0) * part, go = stand.at + stand.seconds, there = Math.min(end, go + run * (1 - part));
        add(start, stand.at, f0, f); add(stand.at, go, f, f); add(go, there, f, f1); add(there, end, f1, f1);
      } else { const there = Math.min(end, start + run); add(start, there, f0, f1); add(there, end, f1, f1); }
    }
    return out;
  },
  kmOf(i, f) { return this.km[i] + (f ? (this.km[i + 1] - this.km[i]) * f : 0); },
  at(trip, t) { // where a train is, or null when it is not on the line
    if (!trip.length || t < trip[0].t0 || t >= trip[trip.length - 1].t1) return null;
    let a = 0, b = trip.length - 1;
    while (a < b) { const m = (a + b) >> 1; if (trip[m].t1 <= t) a = m + 1; else b = m; }
    const s = trip[a], f = s.f0 + (s.f1 - s.f0) * (t - s.t0) / (s.t1 - s.t0);
    return { i: s.i, f, lane: s.lane, station: s.station, km: this.kmOf(s.i, f), moving: s.f0 !== s.f1 };
  },
  // Seconds behind the timetable now: the time since the train should have left this place.
  behind(train, spot, t) {
    let a = 0, b = train.base.length - 1;
    const ahead = (s) => { const km = this.kmOf(s.i, s.f1); return train.dir ? km <= spot.km + 0.01 : km >= spot.km - 0.01; };
    while (a < b) { const m = (a + b) >> 1; if (ahead(train.base[m])) b = m; else a = m + 1; }
    while (a + 1 < train.base.length && Math.abs(this.kmOf(train.base[a + 1].i, train.base[a + 1].f1) - spot.km) < 0.01) ++a;
    const s = train.base[a], x = this.kmOf(s.i, s.f0), y = this.kmOf(s.i, s.f1);
    const due = x === y ? s.t1 : s.t0 + (s.t1 - s.t0) * Math.min(1, Math.max(0, (spot.km - x) / (y - x)));
    return Math.max(0, t - due);
  },
  where(train, at) {
    const k = Engine.operationAt(train, at), q = this.place[train.ops[train.plan[k][0]][2]];
    return q.station ? `in ${this.stations[q.i][1]} station` : `between ${this.stations[q.i][1]} and ${this.stations[q.i + 1][1]}`;
  },
  range(train) { return [train.plan[1][1] + 60, train.plan[train.plan.length - 1][1] - 60]; },
};
