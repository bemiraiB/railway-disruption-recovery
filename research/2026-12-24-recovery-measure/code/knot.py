from fair import *
from rail_recovery.adapters.lns.conversion import build_rail_graph,to_core_agent
from rail_recovery.adapters.lns import pricing as AP
import rail_recovery._lns_core as C
from rail_recovery.core.pricing import PricingSettings,PricingStart
def f(sc):
    p,pl,h=start(400,sc,5,100)
    s=C.LnsSession(build_rail_graph(p.height,p.width,p.transitions),[to_core_agent(t) for t in p.trains],p.current_time,p.horizon,0)
    s.initialize(C.InitialSolution.DELAY_PROPAGATION,10**7)
    T=replace(PricingSettings.trains(),repair_share=0.0,section_prices=False)
    r=s.run_pricing(AP.to_core_request(T,PricingStart.TIMETABLE,15.))
    o=[f'== {sc} feasible {r.feasible} t0 {p.current_time} hit {h}']
    seen={}
    for g in r.last_groups: seen[tuple(sorted(g))]=1
    for g in seen:
        for i in g:
            t=p.trains[i]; q=r.last_plan[i]; ce=[x//4 for x in q.states]
            o.append(f'  group {g} train {i} {t.status.name} broken {i in h} cell {t.current_state//4 if t.current_state>=0 else None} start {q.start_time} first moves {[divmod(c,p.width) for c in list(dict.fromkeys(ce))[:6]]} arr {q.start_time+len(ce)-1} planned {pl[i]} safe {s.paths[i].start_time+len(s.paths[i])-1}')
        a,b=g[:2]; qa,qb=r.last_plan[a],r.last_plan[b]
        o.append('  clash times '+str([(t,divmod(qa.states[t-qa.start_time]//4,p.width)) for t in range(max(qa.start_time,qb.start_time),min(qa.start_time+len(qa),qb.start_time+len(qb))) if qa.states[t-qa.start_time]//4==qb.states[t-qb.start_time]//4][:4]))
    return '\n'.join(o)
with Pool(4) as pool:
    for r in pool.imap(f,(8404,8411,8408,8406)): print(r[:3500])
