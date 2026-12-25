"""Final analysis, simulator. Usage: finflat.py runs.csv"""
import csv,sys,collections,math,random
R=collections.defaultdict(lambda:collections.defaultdict(list));bad=0;mx=0;n=0;rng=random.Random(1);H=collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1])):
    n+=1;R[r['trains'],r['map_seed']][r['method']].append(float(r['late']));bad+=bool(r['plan_error']);mx=max(mx,float(r['wall_seconds']))
    if r['handed_over_at']:H[r['trains'],r['method']].append(float(r['handed_over_at']))
print('runs',n,'bad',bad,'longest',mx)
a=lambda c,m:sum(R[c][m])/len(R[c][m])
for t in('200','400'):
    cs=[c for c in R if c[0]==t];print(t,len(cs),'maps; sprint',round(sum(a(c,'sprint') for c in cs)/len(cs)))
    for m in('old_sprint','lns2_h','push_h'):
        v=[math.log(a(c,'sprint')/a(c,m)) for c in cs];b=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(10000));p=lambda x:100*(math.exp(x)-1)
        print(f"  sprint vs {m:10} {sum(a(c,m) for c in cs)/len(cs):7.0f}  {p(sum(v)/len(v)):6.1f}% ({p(b[250]):.1f} to {p(b[9749]):.1f}) better on {sum(x<0 for x in v)}/{len(v)}")
print({k:round(sum(v)/len(v),2) for k,v in H.items()})
