"""Best possible plan with OR-Tools CP-SAT. Usage: exact.py CASE.json PLAN.json SECONDS  (PLAN = best plan so far, used as a hint)"""
import json,sys,collections
from ortools.sat.python import cp_model
case=json.load(open(sys.argv[1]));plan=json.load(open(sys.argv[2]))
at=collections.defaultdict(dict)
for e in plan['events']:at[e['train']][e['operation']]=e['time']
H=max(e['time'] for e in plan['events'])+20000
m=cp_model.CpModel();res=collections.defaultdict(list);obj=[];C={o['train']:o for o in case['objective']};best=0;floor=0
for n,ops in enumerate(case['trains']):
    # group alternative pieces of track (same successors, same predecessors) into steps
    pred=collections.defaultdict(list)
    for i,o in enumerate(ops):
        for s in o['successors']:pred[s].append(i)
    steps=[[0]]
    while ops[steps[-1][0]]['successors']:steps.append(ops[steps[-1][0]]['successors'])
    t=[];e=0
    for g in steps:
        lo=max(e,ops[g[0]].get('start_lb',0));v=m.new_int_var(lo,H,'');t.append(v);e=lo+ops[g[0]]['min_duration']
        assert all(ops[i]['min_duration']==ops[g[0]]['min_duration'] and ops[i]['successors']==ops[g[0]]['successors'] for i in g)
        k=[i for i in g if i in at[n]][0];m.add_hint(v,at[n][k])
    for j,g in enumerate(steps[:-1]):
        d=m.new_int_var(ops[g[0]]['min_duration'],H,'')
        P=[m.new_bool_var('') for _ in g] if len(g)>1 else [True]
        if len(g)>1:
            m.add_exactly_one(P)
            for p,i in zip(P,g):m.add_hint(p,i in at[n])
        for p,i in zip(P,g):
            for r in ops[i].get('resources',[]):res[r['resource']].append(m.new_optional_interval_var(t[j],d,t[j+1],p,'') if len(g)>1 else m.new_interval_var(t[j],d,t[j+1],''))
        if not ops[g[0]].get('resources'):m.add(t[j+1]>=t[j]+ops[g[0]]['min_duration'])
    th=C[n]['threshold'];floor+=max(0,e-th)
    l=m.new_int_var(max(0,e-th),H,'');m.add(l>=t[-1]-th);obj.append(l);best+=max(0,at[n][steps[-1][0]]-th)
    m.add_hint(l,max(0,at[n][steps[-1][0]]-th))
for v in res.values():
    if len(v)>1:m.add_no_overlap(v)
m.minimize(sum(obj));m.add(sum(obj)<=best)
s=cp_model.CpSolver();s.parameters.max_time_in_seconds=float(sys.argv[3]);s.parameters.num_workers=4
r=s.solve(m)
print(json.dumps({'case':sys.argv[1].split('/')[-1][:-5],'trains':len(case['trains']),'status':s.status_name(r),'hint':best,'found':s.objective_value if r in(2,4) else None,'bound':s.best_objective_bound,'floor':floor,'seconds':round(s.wall_time,1)}),flush=True)
