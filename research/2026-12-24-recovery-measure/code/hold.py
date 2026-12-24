"""Held-out check: breakdowns not used while building. usage: hold.py out seeds lo:hi broken dur [trains]"""
from var import *
V.update(earlyfix_lns=({'WALLS':'1','EARLY':'0.05','ANCHOR':'1','ONLY':'1'},dict(starts=TT,section_prices=False)))
def g(a):
    n,sc,seed,k,dur,v,b=a
    os.environ.pop('ONLY',None)
    if v!='lns8': return f(a)
    p,pl,h=start(n,sc,k,dur); x=solve(p,SearchSettings(8,b,seed=seed)); return (n,sc,seed,k,dur,v,b,*score(pl,x.paths),1,'','','','',find_plan_error(p,x.paths) or '')
if __name__=='__main__':
    out,seeds=sys.argv[1],int(sys.argv[2]); scs=range(*map(int,sys.argv[3].split(':'))); k,dur=int(sys.argv[4]),int(sys.argv[5])
    M=(('lns8',10.),('lns8',30.),('final',10.),('anchor5',10.),('earlyfix_lns',10.))
    jobs=[(400,s,x,k,dur,v,b) for s in scs for x in range(seeds) for v,b in M]
    with Pool(4) as pool, open(out,'w',newline='') as fo:
        w=csv.writer(fo); w.writerow('n sc seed broken dur variant budget net late adopted first_s rounds left early err'.split())
        for r in pool.imap_unordered(g,jobs): w.writerow(r); fo.flush()
