"""New delays for the public cases. Usage: displib_new.py OUT SEED CASE_4.json ...  Same rule as make_recovery.py: every tenth train
on average leaves 5 to 60 minutes after the running timetable (first departure reset to the plan, so old delays are gone)."""
import json,pathlib,random,sys
out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True);seed=int(sys.argv[2]);P=pathlib.Path('/tmp/w/dl/recovery/plans')
for f in map(pathlib.Path,sys.argv[3:]):
    n=f.stem[:-2];case=json.loads(f.read_text());ev=json.loads((P/f'{n}.json').read_text())['events'];rng=random.Random(f'recovery/{seed}/{n}');T=[{} for _ in case['trains']]
    for e in ev:T[e['train']][e['operation']]=e['time']
    for i,ops in enumerate(case['trains']):
        first=ops[0]['successors'];plan=min(T[i][k] for k in first if k in T[i]);wait=rng.randint(300,3600) if rng.random()<.1 else 0
        for k in first:
            assert ops[k].get('start_lb',0)>=plan;ops[k]['start_lb']=plan+wait
    for o in case['objective']:assert o['threshold']==T[o['train']][o['operation']]
    (out/f'{n}_{seed}.json').write_text(json.dumps(case));(out/f'{n}_{seed}.order').write_text(''.join(f"{e['train']} {e['operation']} {e['time']}\n" for e in ev))
