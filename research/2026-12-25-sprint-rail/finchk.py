import json,sys,glob,os;sys.path.insert(0,'/tmp/w/scripts')
from check import check
from multiprocessing import Pool
def one(c):
    case=json.load(open(f'/tmp/w/fin/j/{c}.json'));return [(p,check(case,json.load(open(p)))) for p in glob.glob(f'/tmp/w/fin/r/{c}.*.json')]
R=sum(Pool(4).map(one,[os.path.basename(f)[:-5] for f in glob.glob('/tmp/w/fin/j/*.json')]),[])
print(len(R),'plans',sum(bool(r[1]) for r in R),'bad',[r for r in R if r[1]][:3])
