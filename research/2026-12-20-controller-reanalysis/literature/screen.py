import json, re, math, csv, collections
recs={}
for l in open('/tmp/sr/raw.jsonl'):
    w=json.loads(l)
    r=recs.setdefault(w['id'],{**w,'_families':set(),'_queries':set()})
    r['_families'].add(w['_family']); r['_queries'].add(w['_query'])
def abstract(inv):
    if not inv: return ''
    pos={}
    for word,ps in inv.items():
        for p in ps: pos[p]=word
    return ' '.join(pos[i] for i in sorted(pos))
G={
 'lns': r'large neighbou?rhood search|\blns\b|\balns\b|destroy (and|&) repair|destroy operator|repair operator|ruin and recreate|neighbou?rhood (size|selection)',
 'mapf': r'multi-?agent path ?finding|\bmapf\b|multi-?agent pathfinding|multi-?robot path planning|conflict-based search',
 'rail': r'\brail|\btrain(s)? (schedul|reschedul|dispatch|timetabl|routing|delay)|flatland|dispatching|timetabl',
 'control': r'adaptive|operator selection|algorithm selection|algorithm configuration|portfolio|hyper-?heuristic|bandit|reinforcement learning|imitation learning|learn(ed|ing) to|meta-?reasoning|anytime|time budget|computation(al)? budget|deadline|time limit|parallel|cooperative',
 'budget': r'anytime|time budget|computation(al)? budget|deadline|time limit|remaining time|budget-aware|time-aware|metareasoning|deliberation',
 'parallel': r'parallel|portfolio|multi-?thread|cooperative search|distributed search',
 'search': r'local search|metaheuristic|heuristic search|combinatorial optimi|constraint programming|mixed integer|\bmip\b|\bsat\b|solver',
}
G={k:re.compile(v,re.I) for k,v in G.items()}
rows=[]; stats=collections.Counter()
for r in recs.values():
    t=r.get('title') or ''; a=abstract(r.get('abstract_inverted_index'))
    stats['all']+=1
    if not t: stats['no_title']+=1; continue
    if not a: stats['no_abstract']+=1
    txt=t+' '+a
    h={k:bool(p.search(txt)) for k,p in G.items()}
    ht={k:bool(p.search(t)) for k,p in G.items()}
    score= 3*h['lns']+3*h['mapf']+2*h['rail']+1.5*h['control']+1.5*h['budget']+1*h['parallel']+1*h['search'] + 2*(ht['lns']+ht['mapf']+ht['rail'])
    # relevance rule
    rel = (h['lns'] and (h['control'] or h['mapf'] or h['rail'])) or (h['mapf'] and (h['control'] or h['search'])) \
       or (h['rail'] and (h['search'] or h['mapf'] or h['lns']) and (h['control'] or h['budget'])) \
       or (h['rail'] and re.search(r'reschedul|disruption|dispatch|delay management|conflict resolution',txt,re.I) and re.search(r'optimi|heuristic|learning|search|algorithm',txt,re.I)) \
       or (h['search'] and h['control'] and (h['budget'] or h['parallel'] or re.search(r'algorithm (selection|configuration)|operator selection|hyper-?heuristic',txt,re.I)))
    src=((r.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
    rows.append(dict(openalex_id=r['id'],doi=r.get('doi') or '',title=t,year=r.get('publication_year'),citations=r.get('cited_by_count') or 0,
        venue=src,type=r.get('type'),families=';'.join(sorted(r['_families'])),has_abstract=bool(a),
        tags=';'.join(k for k,v in h.items() if v),score=round(score+0.3*math.log1p(r.get('cited_by_count') or 0),3),relevant=bool(rel),abstract=a[:3000]))
print(stats)
rel=[x for x in rows if x['relevant']]
print('screened (title present)',len(rows),'auto-relevant',len(rel))
rel.sort(key=lambda x:-x['score'])
for i,x in enumerate(rel): x['rank']=i+1
json.dump(rows,open('/tmp/sr/rows.json','w'))
print(collections.Counter(f for x in rel for f in x['families'].split(';')))
