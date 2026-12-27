// draw.js: the line map and the train graph, on canvas. They get everything they need as arguments.
'use strict';
const Draw = {
  colours: {},
  readColours() {
    const probe = document.createElement('i');
    document.body.append(probe);
    for (const n of ['card', 'ink', 'soft', 'line', 'track', 'exp', 'pas', 'gds', 'shade']) { probe.style.color = `var(--${n})`; this.colours[n] = getComputedStyle(probe).color; }
    probe.remove();
  },
  of(cls) { return this.colours[['', 'exp', 'exp', 'pas', 'gds'][cls]]; },
  font: (weight, size) => `${weight} ${size}px "IBM Plex Sans Condensed","IBM Plex Sans",sans-serif`,
  fit(canvas) {
    const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(2, window.devicePixelRatio || 1);
    if (canvas.width !== Math.round(w * d) || canvas.height !== Math.round(h * d)) { canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); }
    const c = canvas.getContext('2d');
    c.setTransform(d, 0, 0, d, 0, 0);
    c.clearRect(0, 0, w, h);
    return [c, w, h];
  },

  // trips: [{train, index, trip}], mark: {index, at, until} or null. Returns click targets.
  map(canvas, trips, t, mark, chosen) {
    const [c, w, h] = this.fit(canvas), C = this.colours, n = Line.km.length, total = Line.km[n - 1], pad = 26, mid = h / 2 - 6, pitch = h < 145 ? 7 : 9;
    const x = Line.km.map((k) => pad + (w - 2 * pad) * k / total);
    const half = x.map((v, i) => Math.max(1, Math.min(11, Math.min(i ? v - x[i - 1] : 99, i < n - 1 ? x[i + 1] - v : 99) / 2 - 3)));
    c.lineWidth = 2; c.strokeStyle = C.track; c.lineCap = 'round';
    for (const lane of [-1, 1]) { c.beginPath(); c.moveTo(x[0] - half[0], mid + lane * pitch); c.lineTo(x[n - 1] + half[n - 1], mid + lane * pitch); c.stroke(); }
    c.lineWidth = 1.4;
    Line.loops.forEach((lanes, i) => { for (const lane of lanes) if (Math.abs(lane) > 1) {
      const y = mid + lane * pitch, main = mid + Math.sign(lane) * pitch, e = half[i], s = Math.min(4, e / 2);
      c.beginPath(); c.moveTo(x[i] - e - s, main); c.lineTo(x[i] - e, y); c.lineTo(x[i] + e, y); c.lineTo(x[i] + e + s, main); c.stroke();
    } });
    // station names: the important ones first, the others where there is room
    const taken = [];
    c.textAlign = 'center'; c.textBaseline = 'alphabetic';
    const first = ['DHO', 'JHS', 'GWL', 'MRA', 'DBA', 'DAA', 'BAO', 'ARI'].map((k) => Line.index[k]);
    for (const i of [...first, ...x.map((_, k) => k).filter((k) => !first.includes(k))]) {
      const name = Line.stations[i][1], big = i === 0 || i === n - 1 || Line.stations[i][0] === 'GWL';
      c.font = this.font(big ? 600 : 500, 13);
      const l = c.measureText(name).width, at = Math.max(l / 2 + 2, Math.min(w - l / 2 - 2, x[i]));
      if (taken.some(([a, b]) => at - l / 2 < b + 9 && at + l / 2 > a - 9)) continue;
      taken.push([at - l / 2, at + l / 2]);
      c.fillStyle = big ? C.ink : C.soft; c.fillText(name, at, h - 5);
    }
    const spots = [];
    for (const { train, index, trip } of trips) { const s = Line.at(trip, t); if (s) spots.push({ train, index, s, late: Line.behind(train, s, t), x: s.station ? x[s.i] : x[s.i] + half[s.i] + 4 + (x[s.i + 1] - half[s.i + 1] - x[s.i] - half[s.i] - 8) * s.f, y: mid + s.lane * pitch }); }
    spots.sort((a, b) => b.train.cls - a.train.cls);
    for (const p of spots) {
      const d = p.train.dir ? -1 : 1, l = 8, r = p.train.cls === 1 ? 4.5 : 3.6;
      c.beginPath(); c.moveTo(p.x - d * l, p.y - r); c.lineTo(p.x + d * (l - 4), p.y - r); c.lineTo(p.x + d * l, p.y); c.lineTo(p.x + d * (l - 4), p.y + r); c.lineTo(p.x - d * l, p.y + r); c.closePath();
      c.lineWidth = 2.5; c.strokeStyle = C.card; c.stroke(); c.fillStyle = this.of(p.train.cls); c.fill();
      if (p.index === chosen) { c.lineWidth = 2; c.strokeStyle = C.ink; c.strokeRect(p.x - 12, p.y - 8, 24, 16); }
    }
    // minutes late: upper side for trains to Jhansi, lower side for trains to Dhaulpur
    const rows = { up: [], down: [] };
    c.font = this.font(600, 13);
    const text = (p, words, side) => {
      const l = c.measureText(words).width, reach = Math.max(1, ...Line.loops.flat().map(Math.abs));
      const at = Math.max(l / 2 + 2, Math.min(w - l / 2 - 2, p.x));
      for (let row = 0; row < 2; ++row) {
        const list = rows[side][row] ||= [];
        if (list.some(([a, b]) => at - l / 2 < b + 4 && at + l / 2 > a - 4)) continue;
        list.push([at - l / 2, at + l / 2]);
        const y = side === 'up' ? mid - reach * pitch - 5 - row * 14 : mid + reach * pitch + 14 + row * 13;
        c.strokeStyle = C.soft; c.lineWidth = 1; c.beginPath(); c.moveTo(p.x, p.y + (side === 'up' ? -6 : 6)); c.lineTo(p.x, y + (side === 'up' ? 2 : -11)); c.stroke();
        c.fillStyle = C.ink; c.fillText(words, at, y); return;
      }
    };
    const stood = mark && t >= mark.at && t < mark.until ? spots.find((p) => p.index === mark.index) : null;
    if (stood) {
      c.lineWidth = 3; c.strokeStyle = C.ink; c.beginPath(); c.arc(stood.x, stood.y, 12, 0, 7); c.stroke();
      text(stood, `Broken down, ${Math.ceil((mark.until - t) / 60)} min left`, stood.train.dir ? 'down' : 'up');
    }
    for (const p of spots.filter((q) => q.late >= 300 && q !== stood).sort((a, b) => b.late - a.late)) text(p, `+${Math.round(p.late / 60)}`, p.train.dir ? 'down' : 'up');
    return spots;
  },

  // The picture without the time cursor; the caller keeps it.
  // o: {trips, changed:Set, from, to, mark, chosen, upto}
  graph(canvas, o, t) {
    const [c, w, h] = this.fit(canvas), C = this.colours, total = Line.km[Line.km.length - 1], small = w < 480;
    const L = small ? 42 : 92, R = 8, T = 8, B = 24, x = (s) => L + (w - L - R) * (s - o.from) / (o.to - o.from), y = (km) => T + (h - T - B) * km / total;
    canvas.scale = { time: (px) => o.from + (o.to - o.from) * (px - L) / (w - L - R), x, y };
    if (o.mark) { // the closed piece of track
      const s = Line.at(Line.trains[o.mark.index].base, o.mark.at), i = s.i, a = y(Line.km[s.station ? i : i]), b = y(Line.km[s.station ? i : i + 1]);
      c.fillStyle = C.shade; c.fillRect(Math.max(L, x(o.mark.at)), Math.min(a, b) - 3, Math.max(0, Math.min(w - R, x(o.mark.until)) - Math.max(L, x(o.mark.at))), Math.abs(b - a) + 6);
    }
    c.lineWidth = 1; c.strokeStyle = C.line; c.font = this.font(500, 13); c.textBaseline = 'middle'; c.textAlign = 'right';
    const used = [];
    const main = ['DHO', 'JHS', 'GWL'];
    [...Line.stations.keys()].sort((a, b) => main.includes(Line.stations[b][0]) - main.includes(Line.stations[a][0])).forEach((i) => {
      const [code, name, km] = Line.stations[i], v = y(km);
      c.beginPath(); c.moveTo(L, v); c.lineTo(w - R, v); c.stroke();
      if (used.some((u) => Math.abs(u - v) < 14)) return;
      used.push(v); c.fillStyle = main.includes(code) ? C.ink : C.soft; c.fillText(small ? code : name, L - 7, v);
    });
    c.textAlign = 'center'; c.textBaseline = 'alphabetic'; c.fillStyle = C.soft;
    const every = (o.to - o.from) / HOUR > 7 ? 2 : 1;
    for (let q = Math.ceil(o.from / HOUR / every) * every; q * HOUR <= o.to; q += every) { const v = x(q * HOUR); c.beginPath(); c.moveTo(v, T); c.lineTo(v, h - B); c.stroke(); c.fillText(clock(q * HOUR), Math.min(w - 18, v), h - 6); }
    c.save(); c.beginPath(); c.rect(L, T - 3, w - L - R, h - T - B + 6); c.clip(); c.lineJoin = 'round';
    const path = (trip) => {
      if (!trip.length || trip[0].t0 > o.to || trip[trip.length - 1].t1 < o.from) return false;
      c.beginPath(); c.moveTo(x(trip[0].t0), y(Line.kmOf(trip[0].i, trip[0].f0)));
      for (const s of trip) c.lineTo(x(s.t1), y(Line.kmOf(s.i, s.f1)));
      return true;
    };
    c.setLineDash([2, 3]); c.lineWidth = 1.2;
    for (const p of o.trips) if (o.changed.has(p.index) || p.index === o.chosen) { c.strokeStyle = this.of(p.train.cls); c.globalAlpha = 0.6; if (path(p.train.base)) c.stroke(); }
    c.setLineDash([]);
    if (o.upto && !o.mark) { c.globalAlpha = 0.18; for (const p of o.trips) { c.strokeStyle = this.of(p.train.cls); if (path(p.trip)) c.stroke(); } }
    if (o.upto) { c.beginPath(); c.rect(L, 0, Math.max(0, x(t) - L), h); c.clip(); }
    for (const p of [...o.trips].sort((a, b) => o.changed.has(a.index) - o.changed.has(b.index) || b.train.cls - a.train.cls)) {
      const strong = o.changed.has(p.index) || !o.mark, own = o.mark && p.index === o.mark.index;
      c.globalAlpha = strong || p.index === o.chosen ? (o.mark ? 1 : 0.75) : 0.22;
      c.lineWidth = (p.train.cls === 1 ? 3 : p.train.cls === 4 ? 1.2 : 1.7) + (own || p.index === o.chosen ? 2 : 0); c.strokeStyle = this.of(p.train.cls);
      if (path(p.trip)) c.stroke();
    }
    c.restore();
    c.strokeStyle = C.ink; c.fillStyle = C.ink;
    if (o.mark && x(o.mark.at) >= L && x(o.mark.at) <= w - R) {
      const s = Line.at(Line.trains[o.mark.index].base, o.mark.at), v = y(s.km), u = x(o.mark.at);
      c.beginPath(); c.arc(u, v, 6, 0, 7); c.fill(); c.lineWidth = 2; c.strokeStyle = C.card; c.stroke();
    }
    if (t >= o.from && t <= o.to) { c.strokeStyle = C.ink; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x(t), T - 4); c.lineTo(x(t), h - B + 3); c.stroke(); }
  },
};
