"""Compare small variants of the method on the fair breakdowns."""
from fair import *
from rail_recovery.core.pricing import PricingSettings,PricingStart
TT=(PricingStart.TIMETABLE,)
V={'anchor5':({'WALLS':'1','EARLY':'0.05','ANCHOR':'1'},dict(starts=TT,section_prices=False)),'anchor5nw':({'EARLY':'0.05','ANCHOR':'1'},dict(starts=TT,section_prices=False)),'early10':({'WALLS':'1','EARLY':'0.1'},dict(starts=TT,section_prices=False)),'early10nw':({'EARLY':'0.1'},dict(starts=TT,section_prices=False)),'early5':({'WALLS':'1','EARLY':'0.05'},dict(starts=TT,section_prices=False)),**{f'r{r}{w}':({'WALLS':'1'} if w else {},dict(starts=TT,section_prices=False,max_rounds=r)) for r in (0,100,300,1000,2000) for w in ('','w')},'final':({},{}),'tt_nosec':({},dict(starts=TT,section_prices=False)),
   'walls':({'WALLS':'1'},{}),'walls_tt_nosec':({'WALLS':'1'},dict(starts=TT,section_prices=False)),'walls_nosec':({'WALLS':'1'},dict(section_prices=False))}
def f(a):
    n,sc,seed,k,dur,v,b=a; env,kw=V[v]; os.environ.pop('ANCHOR',None); os.environ.pop('WALLS',None); os.environ.pop('EARLY',None); os.environ.update(env)
    p,pl,h=start(n,sc,k,dur); T=replace(PricingSettings.trains(),**kw)
    x,runs=solve_priced(p,S(b,pricing=T,seed=seed)); r=runs[0]
    return (n,sc,seed,k,dur,v,b,*score(pl,x.paths),int(any(r.adopted for r in runs)),round(r.seconds,2),r.rounds,r.overloads_at_end,getattr(__import__('rail_recovery.adapters.lns.pricing',fromlist=['x']),'LAST',''),find_plan_error(p,x.paths) or '')
if __name__=='__main__':
    out,vs,b,seeds,scs=sys.argv[1],sys.argv[2].split(','),float(sys.argv[3]),int(sys.argv[4]),range(*map(int,sys.argv[5].split(':')))
    import collections; T=collections.defaultdict(list)
    with Pool(4) as pool, open(out,'w',newline='') as fo:
        w=csv.writer(fo); w.writerow('n sc seed broken dur variant budget net late adopted first_s rounds left early err'.split())
        for r in pool.imap_unordered(f,[(400,s,k,5,100,v,b) for s in scs for k in range(seeds) for v in vs]): w.writerow(r); fo.flush(); T[r[5]].append(r)
    for v in vs:
        R=sorted(T[v]); print(v,'mean net',sum(r[7] for r in R)/len(R),'late',sum(r[8] for r in R)/len(R),'got a plan',sum(r[9] for r in R),'/',len(R),'errors',[r[-1] for r in R if r[-1]]); print('   ',[(r[1],r[7],r[10],r[13]) for r in R])
