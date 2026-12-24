"""Does the safe-mix guarantee hold with NO time to search (cap ~0)? And is the safe plan itself pairwise clash-free?"""
from fair import *
import rail_recovery._lns_core as C
from rail_recovery.adapters.lns.conversion import build_rail_graph,to_core_agent
from rail_recovery.adapters.lns import pricing as AP
from rail_recovery.core.pricing import PricingSettings,PricingStart
os.environ.update(WALLS='1',EARLY='0.05',ANCHOR='1',ONLY='1')
def f(a):
    sc,k,d=a; p,pl,h=start(400,sc,k,d); o=[]
    for cap in (1.0,0.0):
        s=C.LnsSession(build_rail_graph(p.height,p.width,p.transitions),[to_core_agent(t) for t in p.trains],p.current_time,p.horizon,sc)
        s.initialize(C.InitialSolution.DELAY_PROPAGATION,10**9)
        conv=lambda: [TrainPath(q.start_time,tuple(q.states)) if len(q) else None for q in s.paths]
        safe=find_plan_error(p,conv()); r=AP.to_core_request(replace(PricingSettings.trains(),section_prices=False),PricingStart.TIMETABLE,10.); r.early_cap=cap
        x=s.run_pricing(r); o.append((cap,safe,find_plan_error(p,conv()),x.early_plans,x.anchored,round(x.first_plan_seconds,3),x.adopted))
    return sc,k,d,o
if __name__=='__main__':
    with Pool(4) as pool:
        R=list(pool.imap(f,[(s,k,d) for s in range(8400,8420) for k,d in ((1,30),(5,100),(20,200))]))
    for kd in ((1,30),(5,100),(20,200)):
        q=[r for r in R if r[1:3]==kd]
        for c in (0,1):
            e=[r[3][c] for r in q]; print(kd,'cap',e[0][0],'safe invalid',sum(x[1] is not None for x in e),'result invalid',sum(x[2] is not None for x in e),'mix plan',sum(x[3] for x in e),'/20 max anchored',max(x[4] for x in e),'max first s',max(x[5] for x in e),'adopted',sum(x[6] for x in e))
