import sys,os,collections; sys.path.insert(0,os.path.expanduser('~/diag'))
from cmp import *
from multiprocessing import Pool
def rd(f): 
  R=[]
  for l in open(f):
    x=list(map(int,l.split()))[1:]; R.append(list(zip(x[::2],x[1::2])))
  return R
def uses(T,P):
  U=collections.defaultdict(list)
  for i,p in enumerate(P):
    for k in range(len(p)-1):
      r=T[i][p[k][0]].get('resources',[])
      if r: U[r[0]['resource']].append((p[k][1],p[k+1][1],i))
  return U
def go(c):
  T,due=load(c);A=rd(f'data/{c}.ours');B=rd(f'data/{c}.best');ua=uses(T,A);ub=uses(T,B)
  need=collections.defaultdict(set)
  for r,l in ub.items():
    for s,e,i in l:
      for s2,e2,j in ua.get(r,[]):
        if i!=j and s<=e2 and s2<=e: need[i].add(j)
  g=[B[i][-1][1]-A[i][-1][1] for i in range(len(T))]
  res=set()
  for i in range(len(T)):
    S={i};st=[i]
    while st:
      x=st.pop()
      for j in need[x]:
        if j not in S: S.add(j);st.append(j)
    res.add((len(S),sum(g[x] for x in S)))
  good=sorted(x for x in res if x[1]<0)
  return c,len(T),'total gain',sum(g),'smallest improving switches (trains, seconds)',good[:6],'number under 17 trains',sum(x[0]<17 for x in good),'conflicts per train',round(sum(map(len,need.values()))/len(T),1)
if __name__=='__main__':
  for r in Pool(4).imap(go,[f'nor5_{g}_{k}' for g in ('small','large') for k in range(1,6)]): print(*r)
