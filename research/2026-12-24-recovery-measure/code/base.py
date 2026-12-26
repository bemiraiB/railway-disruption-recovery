import sys,pickle,glob
sys.path.insert(0,'/tmp/w/v2/src')
from rail_recovery.core.domain import *
from rail_recovery.adapters.lns import solve_priced
from rail_recovery.core.pricing import PricedRepairSettings as S
for n in (200,400):
  for sc in range(8400,8408):
    p=pickle.load(open(f'/mnt/project-files/research/mapf-arp/v2/problems/{n}_{sc}.pkl','rb'))
    x,_=solve_priced(p,S(0.05))
    ref=sum(t.reference_path.arrival_time for t in p.trains if t.status is not TrainStatus.DONE)
    ff=sum(v for t,v in zip(p.trains,x.free_flow_arrivals) if t.status is not TrainStatus.DONE)
    print(n,sc,'timetable vs solo',ref-ff,'after breakdown (safe plan)',x.initial_delay,'added by breakdown',x.initial_delay-(ref-ff), 'share of delay already in timetable %.0f%%'%(100*(ref-ff)/x.initial_delay))
