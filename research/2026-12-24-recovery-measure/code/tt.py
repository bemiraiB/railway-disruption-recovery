"""Good timetable first: our own method, 180 s, on the saved map without any breakdown."""
import sys,pickle
import room
from room import *
def f(a):
    n,sc=a; p=pickle.load(open(f'{SRC}{n}_{sc}.pkl','rb')); t0=p.current_time
    p=replace(p,horizon=p.horizon+600,trains=tuple(replace(t,earliest_move_time=min(t.earliest_move_time,t0+1) if t.status is TrainStatus.ON_MAP else t.earliest_move_time) for t in p.trains))
    x=None; q=p; c=[]
    for k in range(6):   # 6 rounds of 30 s, each continues from the best plan
        x,_=solve_priced(q,S(30.,seed=k)); c.append(x.final_delay)
        q=replace(q,trains=tuple(replace(t,reference_path=pp,reference_time=(t0 if t.status is TrainStatus.ON_MAP else -1)) if pp else t for t,pp in zip(q.trains,x.paths)))
    pickle.dump((q,x.free_flow_arrivals),open(f'tt/{n}_{sc}.pkl','wb')); return n,sc,x.initial_delay,c,find_plan_error(p,x.paths)
if __name__=='__main__':
    with Pool(4) as pool:
        for r in pool.imap_unordered(f,[(400,s) for s in range(8412,8420)]): print(*r,flush=True)
