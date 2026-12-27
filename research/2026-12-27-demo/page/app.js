// app.js: the guided story, the control room, and the solver runs behind them.
'use strict';
{
const $ = (id) => document.getElementById(id);
const SECONDS = 5, POLICY = 'class 1 16\nclass 2 8\nclass 3 4\nclass 4 1\n';
const COMMON = 'chart=1 order=0.3 switch=0.005 priority=/weights classes=/case.classes';
const METHODS = {
  time: { name: 'Timetable' },
  keep: { name: 'Nobody replans', text: 'nobody replans' },
  rules: { name: 'Controller’s rules (our model)', text: 'the controller’s rules are followed (our model)', program: 'controller', args: 'order=class defect=1 limit=1800' },
  sprint: { name: 'SPRINT-Rail', program: 'solve', args: `method=mix first_mix_share=0.05 mix_share=0.4 ${COMMON}` },
  published: { name: 'MAPF-LNS as published', program: 'solve', args: 'method=lns order=0' },
  lns: { name: 'MAPF-LNS with our additions', program: 'solve', args: `method=lns ${COMMON}` },
  lns2: { name: 'MAPF-LNS2 with our additions', program: 'solve', args: `method=lns2 lns2_group=16 ${COMMON}` },
  push: { name: 'PUSH with our additions', program: 'solve', args: `method=push ${COMMON}` },
};
const RIVALS = ['keep', 'rules', 'published', 'lns', 'lns2', 'push'];
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const S = { mode: 'story', step: 0, t: 0, playing: false, speed: 600, chosen: null, other: 'keep', from: 0, shown: 0, pick: { train: 0, at: 0, mins: 60 } };
let story, room; // the two runs: {train, at, mins, problem, plans, errors}

// ---- solver runs
function newRun(pick) {
  const run = { ...pick, plans: {}, errors: {}, workers: new Set() };
  run.problem = Engine.buildCase(Line, run.train, run.at, run.mins * 60);
  accept(run, 'keep', Engine.keepOrder(run.problem));
  return run;
}
function accept(run, method, events) { // no plan is shown that our checker refuses
  const r = Engine.checkPlan(run.problem, events), stand = { at: run.at, seconds: run.mins * 60 };
  if (r.error) throw new Error(`the checker refused the plan: ${r.error}`);
  r.minutes = r.late.reduce((a, l) => a + l, 0) / 60;
  r.over = r.late.filter((l) => l > 900).length;
  r.weighted = r.late.reduce((a, l, n) => a + l * WEIGHT[run.problem.trains[n].cls], 0) / 60;
  r.changed = new Set(); r.moved = 0; r.number = new Map();
  r.trips = run.problem.trains.map((item, n) => {
    const train = Line.trains[item.index];
    let steps = r.steps[n].map(([op, t]) => [item.original ? item.original[op] : op, t]);
    const k = Engine.operationAt(train, run.at);
    if (k > 0) steps = [...train.plan.slice(0, k + 1), ...steps.slice(1)];
    const planned = new Map(train.plan);
    if (steps.some(([op]) => !planned.has(op))) ++r.moved;
    if (steps.some(([op, t]) => planned.has(op) && Math.abs(planned.get(op) - t) >= 180) || r.late[n] >= 180 || item.index === run.train) r.changed.add(item.index);
    r.number.set(item.index, n);
    return { train, index: item.index, trip: Line.trip(train, steps, item.index === run.train ? stand : null) };
  });
  run.plans[method] = r;
}
function solve(run, method) {
  if (run.plans[method] || (run.busy && run.busy[method])) return run.busy ? run.busy[method] : null;
  const m = METHODS[method];
  return (run.busy ||= {})[method] = new Promise((done) => {
    const worker = new Worker('worker.js');
    run.workers.add(worker);
    const end = (error) => { worker.terminate(); run.workers.delete(worker); if (error) { run.errors[method] = error; console.error(method, error); } done(); refresh(); };
    worker.onmessage = ({ data }) => {
      if (data.started) return;
      if (data.error) return end(data.error);
      try { accept(run, method, data.events); end(); } catch (e) { end(e.message); }
    };
    worker.onerror = (e) => end(e.message || 'the solver could not start');
    const args = m.program === 'solve' ? ['/case.txt', '/out.json', 'seed=0', `seconds=${SECONDS}`, 'timetable_file=/case.order'] : ['/case.txt', '/out.json', '/case.classes', '/weights'];
    worker.postMessage({ program: m.program, files: { ...run.problem.files, weights: POLICY }, args: [...args, ...m.args.split(' ')] });
  });
}
async function solveAll(run) { await solve(run, 'rules'); if (!run.dead) await solve(run, 'sprint'); }
const better = (run) => (run.plans.rules && run.plans.rules.weighted < run.plans.keep.weighted ? 'rules' : 'keep');
const less = (run, key) => (run.plans[key].weighted ? Math.round(100 * (1 - run.plans.sprint.weighted / run.plans[key].weighted)) : 0);

// ---- the story: start and end of each step in the demo's time, and how long it plays
const STEPS = [
  { a: -35, b: 0, s: 10, panes: () => ['time'], title: 'A normal day on a busy line',
    text: () => 'This line runs through Gwalior. Fast trains and slow goods trains share two main tracks. At stations there are extra tracks, where a slow train can wait and let a fast one pass.', stat: () => ['188', 'trains a day, in both directions'] },
  { a: 0, b: 10, s: 8, panes: () => ['keep'], title: 'One train breaks down',
    text: () => `At ${clock(story.at)} the ${label(Line.trains[story.train])} stops ${Line.where(Line.trains[story.train], story.at)}. Nothing can pass it on that track.`, stat: () => [story.mins, 'minutes until it can move again'] },
  { a: 5, b: 150, s: 14, panes: () => ['keep'], title: 'Nobody replans, and the delay spreads',
    text: () => 'Every other train keeps its planned track and its place in the queue. The trains behind must wait, and then they hold up others. The numbers on the map are minutes late.', stat: () => [story.plans.keep.over, 'trains reach the end more than 15 minutes late'] },
  { a: 0, b: 150, s: 14, wait: true, panes: () => ['sprint'], title: 'SPRINT-Rail makes a new plan',
    text: () => `It tries many plans in 5 seconds and keeps the best one. A plan says which station track each train uses and which train goes first. Now ${story.plans.sprint.over} trains are more than 15 minutes late, and with nobody replanning it was ${story.plans.keep.over}.`, stat: () => ['5 s', 'to plan again, live in your browser'] },
  { a: 0, b: 210, s: 14, wait: true, panes: () => [better(story), 'sprint'], title: 'The same breakdown, two plans',
    text: () => { const k = better(story), p = less(story, k); return `Counted by the importance of the trains, SPRINT-Rail has ${Math.abs(p)}% ${p >= 0 ? 'less' : 'more'} lateness than when ${METHODS[k].text}. This is a typical case: we tried 40 random one-hour breakdowns on the open line in daytime, and this one is in the middle.`; },
    stat: () => [`${Math.abs(less(story, better(story)))}%`, `${less(story, better(story)) >= 0 ? 'less' : 'more'} lateness, counted by importance`] },
];
const run = () => (S.mode === 'story' ? story : room);
function go(step) {
  S.step = Math.max(0, Math.min(STEPS.length - 1, step)); S.shown = still ? 1 : 0; S.playing = !still;
  caption(); refresh();
}
function caption() {
  const q = STEPS[S.step], ready = !q.wait || story.plans.sprint, failed = story.errors.sprint;
  $('steps').innerHTML = STEPS.map((s, i) => `<li><button aria-label="Step ${i + 1}: ${s.title}"${i === S.step ? ' aria-current="step"' : ''} data-s="${i}"><i style="--p:${i < S.step ? 100 : 0}%"></i></button></li>`).join('');
  $('title').textContent = q.title;
  $('text').textContent = ready ? q.text() : failed ? `The solver could not finish here: ${failed}` : 'It is calculating now, live in your browser. This takes 5 seconds.';
  $('stat').innerHTML = ready ? `<b>${esc(q.stat()[0])}</b> <span>${esc(q.stat()[1])}</span>` : '';
  $('extra').innerHTML = S.step === 4 && ready ? table(story, ['keep', 'rules', 'sprint'], true) : '';
  $('prev').disabled = S.step === 0;
  $('forward').textContent = S.step === 4 ? 'Try it yourself' : 'Next';
}

// ---- panes
const mark = (r) => ({ index: r.train, at: r.at, until: r.at + r.mins * 60 });
const daily = () => Line.trains.map((train, index) => ({ train, index, trip: train.base }));
const paneKeys = () => (S.mode === 'story' ? STEPS[S.step].panes().map((k) => (k === 'time' || story.plans[k] ? k : 'keep')) : [S.other, 'sprint']);
function layout() { // builds the panes only when their number changes
  const keys = paneKeys();
  $('stage').dataset.panes = keys.length;
  if ($('panes').children.length !== keys.length) {
    $('panes').innerHTML = keys.map((k, i) => `<div class="pane"><h3></h3><canvas class="map" id="map-${i}" role="img" aria-label="Line map with moving trains"></canvas></div>`).join('');
    $('graphs').innerHTML = keys.map((k, i) => `<div><h4></h4><canvas class="graph" id="graph-${i}" role="img" aria-label="Train graph: time from left to right, distance from top to bottom"></canvas></div>`).join('');
  }
  keys.forEach((k, i) => {
    const pane = $('panes').children[i], r = run(), p = r.plans[k], us = k === 'sprint';
    pane.className = us || keys.length === 1 ? 'pane' : 'pane rival';
    const state = k === 'time' ? 'every train on time' : p ? `${p.over} trains over 15 min late at the end, ${num(p.minutes)} minutes late in all` : r.errors[k] ? `no plan: ${r.errors[k]}` : 'calculating, 5 seconds';
    pane.firstChild.innerHTML = `${METHODS[k].name} <span>${esc(state)}</span>`;
    $('graphs').children[i].firstChild.textContent = keys.length > 1 ? `Train graph: ${METHODS[k].name}` : 'Train graph: every line is one train, a flat piece is a train standing';
  });
  return keys;
}
const span = () => ($('stage').clientWidth < 620 ? 3 : 5) * HOUR;
let keysNow = [], spots = [];
function frame() {
  if (!room) return;
  const r = run(), from = S.mode === 'story' ? story.at - 0.6 * HOUR : S.from;
  spots = keysNow.map((k, i) => {
    const p = r.plans[k], trips = p ? p.trips : null, m = k === 'time' ? null : mark(r);
    if (k !== 'time' && !p) { for (const id of [`map-${i}`, `graph-${i}`]) Draw.fit($(id)); return []; }
    const all = trips ? [...trips, ...daily().filter((d) => !p.number.has(d.index))] : daily();
    Draw.graph($(`graph-${i}`), { trips: all, changed: p ? p.changed : new Set(), from, to: from + (S.mode === 'story' ? Math.max(span() - 0.7 * HOUR, 2.9 * HOUR) : span()), mark: m, chosen: S.chosen, upto: S.mode === 'story' }, S.t);
    return Draw.map($(`map-${i}`), all, S.t, m, S.chosen);
  });
  $('clock').textContent = clock(S.t);
  if (S.mode === 'story') { const bar = $('steps').children[S.step]; if (bar) bar.querySelector('i').style.setProperty('--p', `${100 * S.shown}%`); $('pause').textContent = S.playing ? 'Pause' : S.shown >= 1 ? 'Replay' : 'Play'; }
  else { $('time').value = 1000 * (S.t - S.from) / span(); $('play').textContent = S.playing ? 'Pause' : 'Play'; }
}
function storyTime() { const q = STEPS[S.step]; S.t = story.at + 60 * (q.a + (q.b - q.a) * S.shown); }
function refresh() {
  if (!room) return;
  if (S.mode === 'story') { storyTime(); caption(); } else results();
  keysNow = layout(); frame();
  if (S.mode === 'room' && S.chosen !== null) follow(S.chosen, S.followed);
}
let last = 0;
function tick(now) {
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (S.playing && room) {
    if (S.mode === 'story') {
      const q = STEPS[S.step];
      if (!q.wait || story.plans.sprint) {
        S.shown = Math.min(1, S.shown + dt / q.s); storyTime();
        if (S.shown >= 1) { S.playing = false; if (S.step < STEPS.length - 1) { S.hold = now + 1800; } }
      }
    } else { S.t += dt * S.speed; if (S.t >= S.from + span()) { S.t = S.from + span(); S.playing = false; } }
    frame();
  } else if (S.hold && now > S.hold) { S.hold = 0; if (S.mode === 'story' && S.shown >= 1) go(S.step + 1); }
  requestAnimationFrame(tick);
}

// ---- control room
function table(r, keys, short) {
  const rows = keys.filter((k) => r.plans[k] || r.errors[k]).map((k) => { const p = r.plans[k]; return `<tr${k === 'sprint' ? ' class="us"' : ''}><td>${short ? METHODS[k].name.replace(' (our model)', '') : METHODS[k].name}</td>${p ? `<td>${p.over}</td>${short ? '' : `<td>${num(p.minutes)}</td>`}<td>${num(p.weighted)}</td>` : `<td colspan="${short ? 2 : 3}">no plan found</td>`}</tr>`; }).join('');
  const t = `<thead><tr><th>Plan</th><th>Over 15 min late</th>${short ? '' : '<th>Minutes late, all trains</th>'}<th>Weighted lateness</th></tr></thead><tbody>${rows}</tbody>`;
  return short ? `<table>${t}</table>` : t;
}
function results() {
  const p = room.plans, k = better(room), train = Line.trains[room.train];
  if (p.sprint) {
    const x = less(room, k);
    $('verdict').textContent = x > 0 ? `SPRINT-Rail has ${x}% less weighted lateness` : x < 0 ? `SPRINT-Rail is ${-x}% worse here` : 'No difference here';
    $('verdicttext').textContent = `Compared with the better of the first two plans, “${METHODS[k].name.toLowerCase()}”. ${label(train)} stood for ${room.mins} minutes from ${clock(room.at)}, ${Line.where(train, room.at)}. The checker in your browser accepted every plan shown: never two trains on one track.`;
  } else { $('verdict').textContent = room.errors.sprint ? 'The solver could not finish' : 'SPRINT-Rail is calculating'; $('verdicttext').textContent = room.errors.sprint || 'This takes 5 seconds.'; }
  $('plans').innerHTML = table(room, ['keep', 'rules', 'sprint', 'published', 'lns', 'lns2', 'push']);
  const cols = ['keep', 'rules', 'sprint'], late = (key, n) => (p[key] ? p[key].late[n] / 60 : null);
  const spread = (n) => { const v = cols.map((c) => late(c, n)).filter((z) => z !== null); return (Math.max(...v) - Math.min(...v)) * WEIGHT[room.problem.trains[n].cls]; };
  $('worst').innerHTML = '<thead><tr><th>Minutes late at the end</th><th>Nobody replans</th><th>Rules model</th><th>SPRINT-Rail</th></tr></thead><tbody>' + room.problem.trains.map((_, n) => n).sort((a, b) => spread(b) - spread(a)).slice(0, 8).map((n) => `<tr><td>${esc(label(Line.trains[room.problem.trains[n].index]))}</td>${cols.map((c) => `<td>${late(c, n) === null ? '' : num(late(c, n))}</td>`).join('')}</tr>`).join('') + '</tbody>';
}
function pick(index, at) {
  const train = Line.trains[index], [a, b] = Line.range(train);
  S.pick.train = index; S.pick.at = Math.round(Math.max(a, Math.min(b, at)));
  $('train').value = index; $('when').value = Math.round(100 * (S.pick.at - a) / (b - a));
  $('place').textContent = `${clock(S.pick.at)}, ${Line.where(train, S.pick.at)}`;
}
function follow(index, at) {
  S.chosen = index; S.followed = at;
  const train = Line.trains[index], [a, b] = Line.range(train), when = Math.max(a, Math.min(b, at));
  const words = [S.other, 'sprint'].filter((k) => room.plans[k] && room.plans[k].number.has(index)).map((k) => `${METHODS[k].name}: ${num(room.plans[k].late[room.plans[k].number.get(index)] / 60)} min late`);
  $('picked').textContent = `${label(train)}, to ${train.dir ? 'Dhaulpur' : 'Jhansi'}, planned to arrive at ${clock(train.plan[train.plan.length - 1][1])}. ${words.join('. ')}${words.length ? '.' : ''}`;
  $('stophere').hidden = false; $('stophere').textContent = `Break it down at ${clock(when)}`; $('stophere').onclick = () => { pick(index, when); breakdown(); };
  frame();
}
function breakdown() {
  if (room !== story) { room.dead = true; for (const w of room.workers) w.terminate(); }
  room = newRun(S.pick); S.chosen = null; $('picked').textContent = 'Click any train on the map or the graph to follow it.'; $('stophere').hidden = true;
  toIncident(!still); refresh(); solveAll(room); if (S.other !== 'keep') solve(room, S.other);
}
function toIncident(play) { S.from = Math.max(0, room.at - 0.75 * HOUR); S.t = play ? room.at - 600 : room.at + 60 * room.mins; S.playing = play; }
function mode(name) {
  S.mode = name; document.body.dataset.mode = name; S.hold = 0;
  for (const k of ['story', 'room']) if (k === name) $('nav-' + k).setAttribute('aria-current', 'page'); else $('nav-' + k).removeAttribute('aria-current');
  if (name === 'story') go(S.step === 4 ? 0 : S.step); else { S.chosen = null; toIncident(!still); refresh(); }
}
const route = () => mode(location.hash === '#control-room' ? 'room' : 'story');

$('steps').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { S.hold = 0; go(+b.dataset.s); } });
$('prev').addEventListener('click', () => { S.hold = 0; go(S.step - 1); });
$('forward').addEventListener('click', () => { S.hold = 0; if (S.step === 4) location.hash = '#control-room'; else go(S.step + 1); });
$('pause').addEventListener('click', () => { S.hold = 0; if (!S.playing && S.shown >= 1) S.shown = 0; S.playing = !S.playing; storyTime(); frame(); });
$('form').addEventListener('submit', (e) => { e.preventDefault(); breakdown(); });
$('train').addEventListener('change', (e) => { const [a, b] = Line.range(Line.trains[+e.target.value]); pick(+e.target.value, (a + b) / 2); });
$('when').addEventListener('input', (e) => { const [a, b] = Line.range(Line.trains[S.pick.train]); pick(S.pick.train, a + (b - a) * e.target.value / 100); });
$('mins').addEventListener('change', (e) => { S.pick.mins = +e.target.value; });
$('other').addEventListener('change', (e) => { S.other = e.target.value; if (!room.plans[S.other]) solve(room, S.other); refresh(); if (S.chosen !== null) follow(S.chosen, S.followed); });
$('random').addEventListener('click', () => { let i, a, b; do { i = Math.floor(Math.random() * Line.trains.length); [a, b] = Line.range(Line.trains[i]); } while (a < 4 * HOUR || b > 23 * HOUR); pick(i, a + (b - a) * (0.15 + 0.7 * Math.random())); breakdown(); });
$('play').addEventListener('click', () => { if (!S.playing && S.t >= S.from + span() - 1) S.t = S.from; S.playing = !S.playing; frame(); });
$('toincident').addEventListener('click', () => { toIncident(false); S.t = room.at; frame(); });
$('time').addEventListener('input', (e) => { S.playing = false; S.t = S.from + span() * e.target.value / 1000; frame(); });
$('speed').addEventListener('change', (e) => { S.speed = +e.target.value; });
for (const [id, d] of [['back', -1], ['later', 1]]) $(id).addEventListener('click', () => { const old = S.from; S.from = Math.max(0, Math.min(27 * HOUR - span(), S.from + d * span() / 3)); S.t += S.from - old; frame(); });
$('stage').addEventListener('click', (e) => {
  if (S.mode !== 'room' || !e.target.id) return;
  const [kind, i] = e.target.id.split('-'), box = e.target.getBoundingClientRect(), px = e.clientX - box.left, py = e.clientY - box.top;
  let best = null, d = 22;
  if (kind === 'map') for (const p of spots[i] || []) { const q = Math.hypot(p.x - px, p.y - py); if (q < d) { d = q; best = [p.index, S.t]; } }
  if (kind === 'graph' && e.target.scale) {
    const { time, y } = e.target.scale, t = time(px), plan = room.plans[keysNow[i]];
    if (plan) for (const p of plan.trips) { const s = Line.at(p.trip, t); if (s && Math.abs(y(s.km) - py) < d) { d = Math.abs(y(s.km) - py); best = [p.index, t]; } }
  }
  if (best) follow(...best);
});
addEventListener('hashchange', route);
const paint = () => { Draw.readColours(); refresh(); };
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paint);
new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
const resized = new ResizeObserver(() => frame()); resized.observe($('stage'));
if (document.fonts) document.fonts.ready.then(() => frame());

async function boot(saved) {
  try {
    const answer = await fetch('line.json');
    if (!answer.ok) throw new Error(`line.json: ${answer.status}`);
    Line.load(await answer.json());
  } catch (error) { $('title').textContent = 'The line could not be loaded'; $('text').textContent = `${error.message}. Reload the page to try again.`; return; }
  Draw.readColours();
  $('key').innerHTML = [['exp', 4, 'Rajdhani, Shatabdi, Duronto'], ['exp', 2, 'Superfast, mail, express'], ['pas', 2, 'Passenger'], ['gds', 1.5, 'Goods']].map(([c, w, n]) => `<span><i style="border-color:var(--${c});border-width:${w}px"></i>${n}</span>`).join('') + '<span><i style="border-top-style:dotted;border-color:var(--soft)"></i>Timetable</span><span>+20: minutes late</span>';
  $('train').innerHTML = [1, 2, 3, 4].map((c) => `<optgroup label="${CLASS[c]}">` + Line.trains.map((t, i) => [t, i]).filter(([t]) => t.cls === c).sort((a, b) => a[0].plan[1][1] - b[0].plan[1][1]).map(([t, i]) => `<option value="${i}">${esc(label(t))}, ${clock(t.plan[1][1])}</option>`).join('') + '</optgroup>').join('');
  $('other').innerHTML = RIVALS.map((k) => `<option value="${k}">${METHODS[k].name}</option>`).join('');
  story = newRun({ train: Line.trains.findIndex((t) => t.no === '12630'), at: 47100, mins: 60 });
  const known = saved && saved.pick && Line.trains[saved.pick.train];
  if (known) { Object.assign(S.pick, saved.pick); S.step = saved.step || 0; }
  else Object.assign(S.pick, { train: story.train, at: story.at, mins: story.mins });
  $('mins').value = S.pick.mins; pick(S.pick.train, S.pick.at);
  room = story;
  if (known && (saved.pick.train !== story.train || saved.pick.at !== story.at || saved.pick.mins !== story.mins)) { room = newRun(S.pick); }
  route(); requestAnimationFrame(tick);
  await solveAll(story); if (room !== story) solveAll(room);
}
boot();
}
