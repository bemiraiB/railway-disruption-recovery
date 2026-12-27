// engine.js: turns "this train stops here, now" into a problem for the solvers, and checks every plan.
// Works in a page, in a worker and in Node. No solver code is in this file.
(function (root) {
  'use strict';

  // Which operation a train is in at second `at` of its timetable: -1 before it enters, null after it has left.
  function operationAt(train, at) {
    const plan = train.plan;
    if (at < plan[1][1]) return -1;
    if (at >= plan[plan.length - 1][1]) return null;
    let k = 1;
    while (k + 1 < plan.length && plan[k + 1][1] <= at) ++k;
    return k;
  }

  // Everything before `at` has happened and can't change. The problem starts at `at`: trains on the line stand
  // where the timetable has them, trains that have left are gone, and train `stopped` stays put for `seconds`.
  function buildCase(line, stopped, at, seconds) {
    const trains = [];
    line.trains.forEach((train, index) => {
      const k = operationAt(train, at);
      if (k === null) return;
      const due = train.plan[train.plan.length - 1][1];
      if (k === -1) {
        // The timetable's entry time stays the earliest entry.
        const ops = train.ops.map((op) => op.slice());
        for (const n of ops[0].slice(3)) ops[n][0] = Math.max(ops[n][0], train.plan[1][1]);
        trains.push({ index, ops, plan: train.plan.map((s) => s.slice()), due, first: 0, cls: train.cls });
        return;
      }
      const [first, start] = train.plan[k];
      const ops = train.ops.slice(first).map((op) => [op[0], op[1], op[2], ...op.slice(3).map((n) => n - first)]);
      // Only operations that can follow the present one stay; numbers must run on without holes.
      const used = new Array(ops.length).fill(false);
      used[0] = true;
      ops.forEach((op, i) => { if (used[i]) for (const n of op.slice(3)) used[n] = true; });
      const number = [];
      let count = 0;
      used.forEach((u, i) => { number[i] = u ? count++ : -1; });
      const original = [];
      const kept = [];
      ops.forEach((op, i) => {
        if (!used[i]) return;
        original.push(i + first);
        kept.push([Math.max(op[0], at), op[1], op[2], ...op.slice(3).map((n) => number[n])]);
      });
      kept[0][1] = Math.max(0, start + kept[0][1] - at) + (index === stopped ? seconds : 0);
      const plan = train.plan.slice(k).map(([op, time]) => [number[op - first], Math.max(time, at)]);
      trains.push({ index, ops: kept, plan, due, original, cls: train.cls });
    });
    const text = [`${trains.length} ${line.tracks.length} 0`];
    for (const t of trains) {
      text.push(`${t.ops.length} ${t.due}`);
      for (const op of t.ops) text.push([op[0], op[1], op[2], op.length - 3, ...op.slice(3)].join(' '));
    }
    const events = [];
    trains.forEach((t, i) => t.plan.forEach(([op, time], step) => events.push([time, i, step, op])));
    events.sort((a, b) => a[0] - b[0] || order(a, b));
    function order(a, b) { return a[1] === b[1] ? a[2] - b[2] : 0; }
    return {
      trains,
      files: {
        'case.txt': text.join('\n') + '\n',
        'case.order': handOver(trains, events).map((e) => `${e[1]} ${e[3]} ${e[0]}\n`).join(''),
        'case.classes': trains.map((t) => `${t.cls} ${t.index === stopped ? 1 : 0} 0\n`).join(''),
        'case.classes.entry': trains.map((t) => `${line.trains[t.index].plan[1][1]}\n`).join(''),
        'case.classes.single': line.tracks.map((r, i) => (/-/.test(r) && r.split('.').length === 2 ? i : -1)).filter((i) => i >= 0).join('\n') + '\n',
      },
    };
  }

  // Events in the same second: a train leaves a track before the next one takes it.
  function handOver(trains, events) {
    const out = [];
    for (let i = 0; i < events.length;) {
      let j = i;
      while (j < events.length && events[j][0] === events[i][0]) ++j;
      const group = events.slice(i, j);
      while (group.length) {
        const blocked = (e) => {
          const track = trains[e[1]].ops[e[3]][2];
          return group.some((o) => o !== e && ((o[1] === e[1] && o[2] < e[2]) ||
            (track >= 0 && o[1] !== e[1] && o[2] > 0 && trains[o[1]].ops[trains[o[1]].plan[o[2] - 1][0]][2] === track)));
        };
        const next = Math.max(0, group.findIndex((e) => !blocked(e)));
        out.push(group.splice(next, 1)[0]);
      }
      i = j;
    }
    return out;
  }

  // Independent check of a plan against the problem. Returns the lateness of every train, or what is wrong.
  function checkPlan(problem, events) {
    const steps = problem.trains.map(() => []);
    for (const e of events) steps[e.train].push([e.operation, e.time]);
    const use = new Map();
    const late = [];
    for (let n = 0; n < steps.length; ++n) {
      const { ops, due } = problem.trains[n];
      const v = steps[n];
      if (!v.length || v[0][0] !== 0 || ops[v[v.length - 1][0]].length > 3) return { error: `train ${n}: route not complete` };
      for (let i = 0; i < v.length; ++i) {
        const [op, time] = v[i];
        if (time < ops[op][0]) return { error: `train ${n}: too early at ${op}` };
        if (i + 1 === v.length) break;
        const [next, after] = v[i + 1];
        if (!ops[op].slice(3).includes(next)) return { error: `train ${n}: ${op} to ${next} not allowed` };
        if (after < time + ops[op][1]) return { error: `train ${n}: too fast at ${op}` };
        const track = ops[op][2];
        if (track >= 0) {
          if (!use.has(track)) use.set(track, []);
          use.get(track).push([time, after, n]);
        }
      }
      late.push(Math.max(0, v[v.length - 1][1] - due));
    }
    let handovers = 0;
    for (const [track, v] of use) {
      v.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      for (let i = 1; i < v.length; ++i) {
        ++handovers;
        if (v[i][0] < v[i - 1][1] && v[i][2] !== v[i - 1][2]) return { error: `track ${track}: trains ${v[i - 1][2]} and ${v[i][2]} together` };
      }
    }
    return { late, steps, handovers };
  }

  // Nobody replans: every train keeps its planned tracks and every track its planned order of trains;
  // the delay is passed on from train to train.
  function keepOrder(problem) {
    const free = new Map();
    const last = new Array(problem.trains.length).fill(null);
    const events = [];
    for (const row of problem.files['case.order'].trim().split('\n')) {
      const [n, op] = row.split(' ').map(Number);
      const { ops } = problem.trains[n];
      const track = ops[op][2];
      let time = ops[op][0];
      if (track >= 0 && free.has(track) && free.get(track)[1] !== n) time = Math.max(time, free.get(track)[0]);
      if (last[n]) {
        const [before, start] = last[n];
        time = Math.max(time, start + ops[before][1]);
        if (ops[before][2] >= 0) free.set(ops[before][2], [time, n]);
      }
      last[n] = [op, time];
      events.push({ time, train: n, operation: op });
    }
    return events;
  }

  const api = { keepOrder, operationAt, buildCase, checkPlan };
  if (typeof module !== 'undefined') module.exports = api; else root.Engine = api;
})(typeof self !== 'undefined' ? self : this);
