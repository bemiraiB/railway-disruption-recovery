import re,subprocess,os,json,statistics as st,math,random
t=open('/dev/stdin').read()
rows=[]
for l in t.splitlines():
  m=re.match(r"(nor5_\w+) big (\d+) best rest (\d+) (\{.*\})",l)
  if m: rows.append((m[1],int(m[2]),int(m[3]),eval(m[4])))
for k in('ours_10','ours_60','lns8_30','lns16_30'): print(k,'gap without that train %.1f%%'%st.mean(100*(r[3][k][0]/r[2]-1) for r in rows))
for a,b in(('ours_10','lns8_30'),('ours_60','lns8_30')):
  l=[math.log(r[3][a][0]/r[3][b][0]) for r in rows];g=random.Random(0);q=sorted(st.mean(g.choices(l,k=10)) for _ in range(10000));print(a,b,[round(100*(math.exp(x)-1),1) for x in(st.mean(l),q[249],q[9749])],sum(x<0 for x in l))
print('share of best score %.0f-%.0f%%'%(min(100*r[1]/(r[1]+r[2]) for r in rows),max(100*r[1]/(r[1]+r[2]) for r in rows)))
