"""Room check: what does not knowing the repair time cost our current method?"""
import sys,pickle,csv,os
sys.path.insert(0,__import__('os').environ.get('ENG','/tmp/w/v2')+'/src')
from dataclasses import replace
from multiprocessing import Pool
from rail_recovery.core.domain import *
from rail_recovery.adapters.lns import solve_priced
from rail_recovery.core.pricing import PricedRepairSettings as S
from rail_recovery.core.plan_check import find_plan_error
SRC='/mnt/project-files/research/mapf-arp/v2/problems/'
D=(20,60,180)
def set_repair(p,h,when):
    return replace(p,trains=tuple(replace(t,earliest_move_time=when) if t.handle==h else t for t in p.trains))
def advance(p,paths,r,h,repair):
    out=[]
    for t,q in zip(p.trains,paths):
        if t.status is TrainStatus.DONE or q is None or q.arrival_time<=r:
            out.append(replace(t,status=TrainStatus.DONE,reference_path=None)); continue
        e=max(r+1,repair if t.handle==h else t.earliest_move_time)
        if q.start_time>r: out.append(replace(t,status=TrainStatus.OFF_MAP,earliest_move_time=max(e,t.earliest_move_time) ,reference_path=q,reference_time=-1))
        else: out.append(replace(t,status=TrainStatus.ON_MAP,current_state=q.state_at(r),earliest_move_time=e,reference_path=q,reference_time=r))
    return replace(p,current_time=r,trains=tuple(out))
def arr(paths): return {i:q.arrival_time for i,q in enumerate(paths) if q}
def run(p,b,seed):
    x,_=solve_priced(p,S(b,seed=seed)); err=find_plan_error(p,x.paths)
    return x,err
def job(a):
    n,sc,seed=a; p=pickle.load(open(f'{SRC}{n}_{sc}.pkl','rb')); t0=p.current_time
    p=replace(p,horizon=p.horizon+400)
    b=max((t for t in p.trains if t.status is TrainStatus.ON_MAP),key=lambda t:t.earliest_move_time); h=b.handle
    r=t0+D[0]; rows=[]; first={}; ff={}
    for g in D:
        x,err=run(set_repair(p,h,t0+g),10.,seed); first[g]=x
        ff[g]=sum(v for v in x.free_flow_arrivals if v is not None)
        rows.append((n,sc,seed,'stage1',g,g,10,x.initial_delay,x.final_delay,err or ''))
    for g in D:
        for d in D:
            q=advance(p,first[g].paths,r,h,t0+d); base=arr(first[g].paths)
            for bud in ((3.,10.,30.) if (g,d)==(20,180) else (10.,)):
                y,err=run(q,bud,seed); a2=dict(base); a2.update(arr(y.paths))
                rows.append((n,sc,seed,'stage2',g,d,bud,y.initial_delay,sum(a2.values())-ff[d],err or ''))
    return rows
if __name__=='__main__':
    out,n,scs,seeds=sys.argv[1],int(sys.argv[2]),range(*map(int,sys.argv[3].split(':'))),range(int(sys.argv[4]))
    with Pool(4) as pool, open(out,'w',newline='') as f:
        w=csv.writer(f); w.writerow('n sc seed stage guess true budget init final err'.split())
        for rows in pool.imap_unordered(job,[(n,s,k) for k in seeds for s in scs]): w.writerows(rows); f.flush()
