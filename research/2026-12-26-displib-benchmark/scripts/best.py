import re,html,json,glob,subprocess
t=open('/tmp/w/site/index.html').read(); best={}
t=re.sub(r'</t[dh]>','|',t);t=re.sub(r'<[^>]+>','',t);t=re.sub(r'\s+','',t)
for n,v in re.findall(r'((?:smi|nor|swi|wab)[a-z0-9_]*?_\d+)\|\d+\|\d+\|\d+\|(\d+)\(',t): best[n]=int(v)
print(len(best))
at7='''141607 9672|145791 -1774|121948 30694|138726 -5096|129493 14393|127624 7299|125161 21340|100352 16699|113191 10337|130166 -3050|140696 -12834|133456 -3231|91603 26272|122546 1207|124887 5062|107823 20259|18003 -948|16156 322|19179 -412|21103 -938|25298 -43|22540 778|21274 5212|27450 -7312|20601 3515|26768 1982|23676 513|24214 -1643|19324 -260|19626 312|20035 1357|15742 3273'''.split('|')
names=[f'wab_large_{i}' for i in range(1,17)]+[f'wab_small_{i}' for i in range(1,17)]
atmos={}
for n,x in zip(names,at7):
    u,d=map(int,x.split()); atmos[n]=u; 
    if u+d!=best[n]: print('mismatch',n,u+d,best[n])
eth={}
E10='148862 164869 144652 140267 146609 146285 136442 119587 112732 129704 122636 125812 112263 113559 126544 137132 18746 17994 19001 33430 32830 27993 21340 22496 23560 27073 25752 30739 20131 25833 22344 19514'.split()
E60='129289 144324 129241 150694 131238 128161 125082 106498 117674 119841 117077 111613 111539 117243 111023 119814 21119 18793 19917 22607 24915 21632 21572 21304 23074 24877 23579 22557 19856 19532 22994 16090'.split()
e10=dict(zip(names,map(int,E10)));e60=dict(zip(names,map(int,E60)))
t6={'nor4_large_4':13260,'nor5_small_1':57443,'nor5_small_2':66751,'nor5_small_3':57446,'nor5_small_4':57361,'nor5_small_5':62744,'nor5_large_1':72713,'nor5_large_2':76410,'nor5_large_3':69910,'nor5_large_4':69519,'nor5_large_5':67277}
opt5=set(best)-set(names)-{k for k in t6 if k.startswith('nor5')}|{'nor5_small_3','nor5_small_4'}
out={}
for n,b in best.items():
    c={'DISPLIB list':b}
    if n in atmos: c['ATMOS 2026']=atmos[n]; c['ETH 10 min']=e10[n]; c['ETH 1 h']=e60[n]
    if n in t6: c['ATMOS 2026']=t6[n]
    m=min(c.values()); out[n]={'best':m,'source':next(k for k in c if c[k]==m),'proven':n in opt5,**c}
json.dump(out,open('/tmp/w/best.json','w'),indent=1)
old=json.load(open('/mnt/project-files/research/displib/order/best_published.json'))
print({k:(v,out[k]['best']) for k,v in old.items() if out[k]['best']!=v}, sum(v['proven'] for v in out.values()))
# check list values with the published solution files
bad=0
for f in glob.glob('/tmp/w/sol/**/*.json',recursive=True):
    n=re.match(r'((?:smi|nor|swi|wab)_?\w*?_\d+)_',f.split('/')[-1]+'_').group(1)
    p=glob.glob(f'/tmp/w/prob/**/{n}.json',recursive=True)[0]
    r=subprocess.run(['taskset','-c','3','python3','-I','/tmp/w/ver/displib_verify.py',p,f],capture_output=True,text=True).stdout
    m=re.search(r'objective value (\d+)',r)
    if not m or int(m[1])!=best[n]: bad+=1; print(n,best[n],m and m[1])
print('site solutions wrong',bad)
