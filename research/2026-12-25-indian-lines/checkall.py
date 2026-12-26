import json,sys;sys.path.insert(0,'/tmp/w/scripts')
from check import check
from multiprocessing import Pool
def one(c):
    case=json.load(open(f'/tmp/w/test/{c}.json'));o=[]
    for d in('t1','t10'):
        for m in('mix','lns','lns2','push'):
            for s in(0,1):o.append((c,d,m,s,check(case,json.load(open(f'/tmp/w/{d}/{c}.{m}.{s}.json')))))
    return o
import glob
R=sum(Pool(4).map(one,[f[12:-5] for f in glob.glob('/tmp/w/test/*.json')]),[])
print(len(R),'plans',[r for r in R if r[4]][:5],'bad',sum(bool(r[4]) for r in R))
