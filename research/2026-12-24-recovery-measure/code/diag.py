from fair import *
from rail_recovery.core.pricing import PricingSettings,PricingStart
def f(a):
    sc,name=a; p,pl,h=start(400,sc,5,100); T=PricingSettings.trains()
    st={'tt':(PricingStart.TIMETABLE,),'scr':(PricingStart.SCRATCH,),'tt_nosec':(PricingStart.TIMETABLE,)}[name]
    x,runs=solve_priced(p,S(20.,pricing=replace(T,starts=st,section_prices='nosec' not in name),seed=0)); r=runs[0]
    return sc,name,'final',*score(pl,x.paths),'feasible',r.feasible,'repaired',r.repaired,'rounds',r.rounds,'searches',r.searches,'perturb',r.perturbations,'clash start/end',r.overloads_at_start,r.overloads_at_end,'after pricing',r.delay_after-x.initial_delay,'sec %.1f'%r.seconds
with Pool(4) as pool:
    for r in pool.imap(f,[(s,n) for s in (8400,8403,8404,8408,8410,8411) for n in ('tt','tt_nosec','scr')]): print(*r,flush=True)
