"""Best possible plan with CP-SAT, tighter model. Usage: exact2.py CASE.json PLAN.json SECONDS
Interchangeable tracks of a station (single lines) are a capacity; latest times follow from the best plan so far."""
import json,sys,collections
from ortools.sat.python import cp_model
case=json.load(open(sys.argv[1]));plan=json.load(open(sys.argv[2]))
at=collections.defaultdict(dict)
for e in plan['events']:at[e['train']][e['operation']]=e['time']
C={o['train']:o['threshold'] for o in case['objective']};S={};early={};best=0;fl={}
for n,ops in enumerate(case['trains']):
    st=[[0]]
    while ops[st[-1][0]]['successors']:st.append(ops[st[-1][0]]['successors'])
    e=0;E=[]
    for g in st:
        lo=max(e,ops[g[0]].get('start_lb',0));E.append(lo);e=lo+ops[g[0]]['min_duration']
        assert all(ops[i]['min_duration']==ops[g[0]]['min_duration'] for i in g)
    S[n]=st;early[n]=E;fl[n]=max(0,E[-1]-C[n]);best+=max(0,at[n][st[-1][0]]-C[n])
room=best-sum(fl.values())
m=cp_model.CpModel();single=collections.defaultdict(list);multi=collections.defaultdict(list);obj=[]
for n,ops in enumerate(case['trains']):
    st=S[n];L=[0]*len(st);L[-1]=C[n]+fl[n]+room
    for j in range(len(st)-2,-1,-1):L[j]=L[j+1]-ops[st[j][0]]['min_duration']
    t=[]
    for j,g in enumerate(st):
        v=m.new_int_var(early[n][j],L[j],'');t.append(v);m.add_hint(v,at[n][[i for i in g if i in at[n]][0]])
    for j,g in enumerate(st[:-1]):
        o=ops[g[0]];r=[x['resource'] for i in g for x in ops[i].get('resources',[])]
        if not r:m.add(t[j+1]>=t[j]+o['min_duration']);continue
        d=m.new_int_var(o['min_duration'],L[j+1]-early[n][j],'');iv=m.new_interval_var(t[j],d,t[j+1],'')
        (single if len(r)==1 else multi)[tuple(sorted(r))].append(iv)
    l=m.new_int_var(fl[n],fl[n]+room,'');m.add(l>=t[-1]-C[n]);obj.append(l);m.add_hint(l,max(0,at[n][st[-1][0]]-C[n]))
names=[x for k in list(single)+list(multi) for x in k];assert len(names)==len(set(names)),'tracks not interchangeable'
for v in single.values():m.add_no_overlap(v)
for k,v in multi.items():m.add_cumulative(v,[1]*len(v),len(k))
m.minimize(sum(obj));s=cp_model.CpSolver();s.parameters.max_time_in_seconds=float(sys.argv[3]);s.parameters.num_workers=4
s.parameters.use_precedences_in_disjunctive_constraint=True;s.parameters.use_disjunctive_constraint_in_cumulative=True
r=s.solve(m);print(json.dumps({'case':sys.argv[1].split('/')[-1][:-5],'status':s.status_name(r),'hint':best,'found':s.objective_value if r in(2,4) else None,'bound':s.best_objective_bound,'floor':sum(fl.values()),'seconds':round(s.wall_time,1)}),flush=True)
