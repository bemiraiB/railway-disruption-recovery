import json,re,os
P={}
for f in('p.json','p_ax.json','p_cite.json','p_s2.json'):
    if os.path.exists(f):
        for k,v in json.load(open(f)).items(): P.setdefault(k,v)
G={'dom':r'train|rail|path.?finding|mapf|multi.?(agent|robot)|flight|aircraft|job.?shop|列车|铁路',
'pert':r'disrupt|delay|breakdown|malfunction|perturb|reschedul|disturb|blockage|fail|recover|晚点|延误|故障|调整',
'fall':r'fall.?back|back-?up plan|safe (plan|path|state|schedule)|always feasible|guarantee\w* (a )?(feasib|valid|conflict-free|collision-free)|contingency|right.?shift|initial feasible|previous(ly)? (plan|path|solution)|original (plan|path|schedule|timetable)|备用|可行',
'rep':r'repair|replan|re-?insert|ejection|recursive|iterativ|neighbo|destroy|remov|partial|冲突|邻域'}
r=[]
for v in P.values():
    x=(v['t']+' '+v['a']).lower();h={k:len(set(re.findall(g,x))) for k,g in G.items()}
    if h['dom']and h['fall']and(h['rep']or h['pert']): r.append((min(h['fall'],3)*2+min(h['rep'],3)+min(h['pert'],2),v))
r.sort(key=lambda z:(-z[0],-(z[1]['y']or 0)))
print(len(P),sum(1 for v in P.values() if v['a']),len(r))
for s,v in r[:130]:print(s,v['y'],v['t'][:120],v['u'][-44:])
