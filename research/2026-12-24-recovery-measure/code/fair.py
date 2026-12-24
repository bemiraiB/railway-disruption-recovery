"""Real recovery: good timetable, bigger breakdown, count only delay ADDED by the breakdown."""
import random
from room import *
from rail_recovery.adapters.lns import solve
from rail_recovery.core.settings import SearchSettings
def start(n,sc,k,dur,wait=100):
    q,_=pickle.load(open(f'/tmp/w/tt/{n}_{sc}.pkl','rb')); r=q.current_time+wait
    plan={t.handle:t.reference_path for t in q.trains if t.status is not TrainStatus.DONE}
    p=advance(q,[t.reference_path for t in q.trains],r,-1,0)
    on=[t.handle for t in p.trains if t.status is TrainStatus.ON_MAP]
    hit=random.Random(sc).sample(on,min(k,len(on)))
    p=replace(p,trains=tuple(replace(t,earliest_move_time=r+dur) if t.handle in hit else t for t in p.trains))
    planned={t.handle:t.reference_path.arrival_time for t in p.trains if t.status is not TrainStatus.DONE}
    return p,planned,hit
def score(planned,paths):
    a=arr(paths); d=[a[h]-v for h,v in planned.items()]
    return sum(d),sum(x for x in d if x>0)
def job2(a):
    n,sc,seed,k,dur=a; p,planned,hit=start(n,sc,k,dur); rows=[]
    for name,b in (('safe',0.01),('lns8',10.),('lns8',30.),('ours',10.),('ours',30.)):
        x=solve(p,SearchSettings(8,b,seed=seed)) if name=='lns8' else solve_priced(p,S(b,seed=seed))[0]
        if name=='safe':
            from rail_recovery.adapters.lns.conversion import build_rail_graph,to_core_agent
            import rail_recovery._lns_core as C
            s=C.LnsSession(build_rail_graph(p.height,p.width,p.transitions),[to_core_agent(t) for t in p.trains],p.current_time,p.horizon,0)
            s.initialize(C.InitialSolution.DELAY_PROPAGATION,10**9)
            paths=[TrainPath(q.start_time,tuple(q.states)) if len(q) else None for q in s.paths]
        else: paths=x.paths
        rows.append((n,sc,seed,k,dur,name,b,len(planned),*score(planned,paths),find_plan_error(p,paths) or ''))
    return rows
if __name__=='__main__':
    out=sys.argv[1]; jobs=[(int(n),s,k,int(c),int(d)) for n,lo,hi,c,d in [a.split(':') for a in sys.argv[3:]] for s in range(int(lo),int(hi)) for k in range(int(sys.argv[2]))]
    with Pool(4) as pool, open(out,'w',newline='') as f:
        w=csv.writer(f); w.writerow('n sc seed broken dur method budget active net late err'.split())
        for rows in pool.imap_unordered(job2,jobs): w.writerows(rows); f.flush()
