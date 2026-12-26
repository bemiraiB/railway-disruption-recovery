# Count parallel tracks at every station and between stations from OSM geometry.
import pickle,collections,math,json,sys,shapely,numpy as np,pyarrow.parquet as pq
from shapely import STRtree,LineString,Point
sys.path.insert(0,'/tmp/w/scripts')
tr,st=pickle.load(open('/tmp/w/data/tt.pkl','rb'))
L=dict(MGS_NYN=('MGS','NYN'),ALD_CNB=('ALD','CNB'),TDL_PNK=('TDL','PNK'),IGP_MMR=('IGP','MMR'),ET_AMLA=('ET','AMLA'),KGP_BHC=('KGP','BHC'),KUR_BAM=('KUR','BAM'),WADI_RC=('WADI','RC'),DHO_JHS=('DHO','JHS'),JHS_BINA=('JHS','BINA'),GKP_CPR=('GKP','CPR'),BTE_BKI=('BTE','BKI'),BXN_IDH=('BXN','IDH'),AWR_MTJ=('AWR','MTJ'),DKJ_YP=('DKJ','YP'),NGP_TMR=('NGP','TMR'))
t=pq.read_table('/tmp/w/data/rail.parquet',columns=['geometry','class','rail_flags']).to_pylist()
G=[]
for r in t:
    fl={v for f in r['rail_flags'] or [] for v in f['values']}
    if r['class'] not in('standard_gauge','unknown') or fl&{'is_under_construction','is_abandoned','is_disused'}:continue
    G.append(shapely.from_wkb(r['geometry']))
tree=STRtree(G);out={}
def cut(x,y,ang,half):
    # cut of +-half metres perpendicular to the track; number of tracks crossed
    kx=111320*math.cos(math.radians(y));ky=110570
    dx,dy=-math.sin(ang)*half/kx,math.cos(ang)*half/ky
    c=LineString([(x-dx,y-dy),(x+dx,y+dy)]);pts=[]
    for i in tree.query(c,predicate='intersects'):
        g=G[i].intersection(c)
        for p in getattr(g,'geoms',[g]):
            p=p.centroid;pts.append(c.project(p)/c.length*2*half)
    pts.sort();return sum(1 for i,p in enumerate(pts) if i==0 or p-pts[i-1]>2.5)
def near(x,y,far):
    b=shapely.box(x-far/1e5,y-far/1e5,x+far/1e5,y+far/1e5);best=None
    P=Point(x,y)
    for i in tree.query(b):
        d=G[i].distance(P)*1.07e5
        if d<far and(best is None or d<best[0]):best=(d,i)
    if not best:return None
    g=G[best[1]];s=g.project(P);l=g.length;a,b2=g.interpolate(max(0,s-3e-4)),g.interpolate(min(l,s+3e-4));q=g.interpolate(s)
    kx=math.cos(math.radians(y));return best[0],q.x,q.y,math.atan2(b2.y-a.y,(b2.x-a.x)*kx)
for n,(a,b) in L.items():
    seqs=collections.Counter()
    for o in tr.values():
        c=[x[0] for x in o]
        if a in c and b in c:
            i,j=c.index(a),c.index(b);s=c[min(i,j):max(i,j)+1];seqs[tuple(s if i<j else s[::-1])]+=1
    s=max(seqs.items(),key=lambda z:z[1])[0]
    s=[x for x in s if st[x][1]];pos=[st[x][1] for x in s];rows=[]
    for k,(x,y) in enumerate(pos):
        q=near(x,y,1500);cnt=None
        p0=pos[max(0,k-1)];p1=pos[min(len(pos)-1,k+1)];kx=math.cos(math.radians(y))
        if q:
            ux,uy=math.cos(q[3]),math.sin(q[3]);cnt=0
            for m in(-450,-300,-150,0,150,300,450):
                cnt=max(cnt,cut(q[1]+ux*m/1.1132e5/kx,q[2]+uy*m/1.1057e5,q[3],120))
        seg=[]
        if k+1<len(pos):
            for f in(.3,.4,.5,.6,.7):
                z=near(x+(pos[k+1][0]-x)*f,y+(pos[k+1][1]-y)*f,2500)
                if z:seg.append(cut(z[1],z[2],z[3],60))
        rows.append((s[k],round(q[0]) if q else None,cnt,sorted(seg)))
    out[n]=rows;print(n,[(r[0],r[1],r[2]) for r in rows],'\n   between:',[r[3][len(r[3])//2] for r in rows if r[3]])
json.dump({k:[list(r) for r in v] for k,v in out.items()},open('/tmp/w/data/tracks.json','w'))
