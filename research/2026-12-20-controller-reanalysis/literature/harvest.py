import json, time, urllib.request, urllib.parse, sys, subprocess
Q = {
 "F1_MAPF_LNS": ["multi-agent path finding large neighborhood search", "anytime multi-agent path finding", "multi-agent path finding learning", "multi-agent pathfinding"],
 "F2_ALNS": ["adaptive large neighborhood search", "large neighborhood search learning destroy repair", "large neighborhood search neighborhood size", "adaptive operator selection metaheuristic"],
 "F3_parallel": ["parallel large neighborhood search", "cooperative parallel metaheuristic", "parallel algorithm portfolio", "parallel local search solution sharing"],
 "F4_selection_config": ["per-instance algorithm selection", "automated algorithm configuration", "dynamic algorithm configuration", "hyper-heuristic reinforcement learning"],
 "F5_anytime_meta": ["anytime algorithm control metareasoning", "deliberation scheduling time budget", "time-bounded search remaining time budget heuristic"],
 "F6_railway": ["train rescheduling disruption", "railway dispatching real-time traffic management", "railway disruption management recovery", "train timetable rescheduling optimization"],
 "F7_flatland": ["Flatland railway multi-agent", "train scheduling multi-agent reinforcement learning"],
 "F8_learn_to_search": ["learning to search combinatorial optimization neighborhood", "neural large neighborhood search", "reinforcement learning local search combinatorial optimization", "learning to configure solver time limit"],
}
CAP=int(sys.argv[1]) if len(sys.argv)>1 else 400
SEL="id,doi,title,publication_year,cited_by_count,abstract_inverted_index,primary_location,type,relevance_score"
out=open('/tmp/sr/raw.jsonl','w'); n=0
def get(url):
    for a in range(5):
        p=subprocess.run(["curl","-s","-m","90","-A","curl/8.5.0",url],capture_output=True,text=True)
        try: return json.loads(p.stdout)
        except Exception: time.sleep(2+3*a)
    raise RuntimeError(p.stdout[:300])
for fam,qs in Q.items():
    for q in qs:
        page=1; got=0
        while page and got<CAP:
            url="https://api.openalex.org/works?"+urllib.parse.urlencode({"search":q,"per-page":200,"select":SEL})+"&page="+str(page)
            d=get(url); res=d.get('results',[])
            if not res: break
            for w in res:
                w['_family']=fam; w['_query']=q; out.write(json.dumps(w)+"\n"); got+=1; n+=1
                if got>=CAP: break
            page=page+1; time.sleep(0.15)
        print(fam,q,got,flush=True)
print('total raw',n)
