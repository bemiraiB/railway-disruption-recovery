import json, re, collections
rows=json.load(open('/tmp/sr/rows.json'))
rel=sorted([x for x in rows if x['relevant']],key=lambda x:-x['score'])
fams=['F1_MAPF_LNS','F2_ALNS','F3_parallel','F4_selection_config','F5_anytime_meta','F6_railway','F7_flatland','F8_learn_to_search']
pick={}
for f in fams:
    for x in [x for x in rel if f in x['families']][:45]: pick[x['openalex_id']]=x
Qs={'Q1_size':r'neighbou?rhood size|destroy (size|degree|rate)|number of (agents|customers|variables) (to )?(remove|destroy|relax)|adaptive neighbou?rhood|degree of destruction|relaxation size',
    'Q2_budget':r'anytime|time budget|computation(al)? budget|deadline|remaining time|time limit|budget-aware|metareasoning|deliberation',
    'Q3_parallel':r'parallel (large neighbou?rhood|lns|alns|local search|metaheuristic|portfolio)|cooperative|solution sharing|portfolio',
    'Q4_rail':r'\brail|\btrains?\b|flatland'}
for x in rel:
    txt=x['title']+' '+x['abstract']
    q=[k for k,p in Qs.items() if re.search(p,txt,re.I)]
    x['questions']=';'.join(q)
    if ('Q1_size' in q and ('lns' in x['tags'])) or ('Q3_parallel' in q and 'lns' in x['tags']) or ('Q2_budget' in q and ('lns' in x['tags'] or 'mapf' in x['tags'])) or ('Q4_rail' in q and ('lns' in x['tags'] or 'mapf' in x['tags'])):
        pick[x['openalex_id']]=x
S2=sorted(pick.values(),key=lambda x:-x['score'])
print('stage2',len(S2)); print(collections.Counter(q for x in S2 for q in x['questions'].split(';') if q))
json.dump(S2,open('/tmp/sr/s2.json','w'))
for x in S2:
    print(f"{x['year']}|{x['citations']}|{x['questions']}|{x['title'][:110]}")
