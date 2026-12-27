import csv,json,statistics as st
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
R=list(csv.DictReader(open('/tmp/w/table.csv'))); old={}
for l in open('/tmp/w/runold/runs.jsonl'):
    r=json.loads(l); old[r['case']]=r['score']
src={'DISPLIB list':'DISPLIB website','ATMOS 2026':'Stärk et al. 2026','ETH 1 h':'Fuchs et al. 2026 (1 hour)','ETH 10 min':'Fuchs et al. 2026 (10 min)'}
G=[('smi_close','Siemens, no gap between trains'),('smi_headway','Siemens, with gap between trains'),('swi','Swiss Railways'),('nor1_critical','Norway 1, small'),('nor1_full','Norway 1, full day'),('nor2','Norway 2'),('nor3','Norway 3'),('nor4_small','Norway 4, 6 hours'),('nor4_large','Norway 4, full day'),('nor5_small','Norway 5 (Oslo), 6 hours'),('nor5_large','Norway 5 (Oslo), full day'),('wab_small','Wabtec, 16 hours'),('wab_large','Wabtec, 24 hours')]
name=lambda c:next(n for k,n in G if c.rsplit('_',1)[0]==k)
W=Workbook(); s=W.active; s.title='Summary'; f=W.create_sheet('All 112 problems'); n=W.create_sheet('How it was done')
head=PatternFill('solid',fgColor='1F3A5F'); col={'win':'C6E7CE','tie':'E3ECF7','lose':'F9DAD5'}
bold=Font(name='Arial',bold=True,size=10); norm=Font(name='Arial',size=10); white=Font(name='Arial',bold=True,size=10,color='FFFFFF')
def header(w,row,cells,widths):
    for i,(c,x) in enumerate(zip(cells,widths),1):
        a=w.cell(row,i,c); a.font=white; a.fill=head; a.alignment=Alignment(wrap_text=True,vertical='center',horizontal='left' if i==1 else 'center'); w.column_dimensions[L(i)].width=x
    w.row_dimensions[row].height=48
# full table
H=['Problem','Group','Best known score','Where it comes from','Proven best possible?','SPRINT-Rail, 10 s (middle of 5 runs)','Result at 10 s','SPRINT-Rail, 60 s (middle of 3 runs)','Result at 60 s','Gap at 60 s','Best single run (all 8)','Version of 23 Dec, 60 s (1 run)']
header(f,1,H,[17,30,12,27,13,17,10,17,10,10,14,17])
for i,r in enumerate(R,2):
    b=int(r['best_known']); num=lambda x:int(float(x))
    v=[r['case'],name(r['case']),b,src[r['source']],'yes' if r['proven_best']=='True' else 'no',num(r['median_10']),r['result_10'],num(r['median_60']),r['result_60'],f'=IF(C{i}=0,"",(H{i}-C{i})/C{i})',min(num(r['best_10']),num(r['best_60'])),old.get(r['case'])]
    for j,x in enumerate(v,1):
        a=f.cell(i,j,x); a.font=norm; a.alignment=Alignment(horizontal='left' if j in(1,2,4) else 'center' if j in(5,7,9) else 'right')
        if j in(3,6,8,11,12): a.number_format='#,##0'
        if j==10: a.number_format='0.0%'
        if j in(7,9): a.fill=PatternFill('solid',fgColor=col[x])
f.freeze_panes='B2'; f.auto_filter.ref=f'A1:L{len(R)+1}'
# summary
s['A1']='SPRINT-Rail against the best known scores on DISPLIB'; s['A1'].font=Font(name='Arial',bold=True,size=14)
s['A2']='One processor core per run. Lower score is better. Win: our typical run is below the best known score. Tie: equal. Lose: above.'; s['A2'].font=norm
header(s,4,['Group','Problems','Win (60 s)','Tie (60 s)','Lose (60 s)','Average gap (60 s)','Win (10 s)','Tie (10 s)','Lose (10 s)'],[36,11,10,10,10,13,10,10,10])
q="'All 112 problems'!"; e=len(R)+1
for i,(k,nm) in enumerate(G,5):
    s.cell(i,1,nm); s.cell(i,2,f'=COUNTIF({q}B$2:B${e},A{i})')
    for j,(c,x) in enumerate((('I','win'),('I','tie'),('I','lose')),3): s.cell(i,j,f'=COUNTIFS({q}B$2:B${e},A{i},{q}{c}$2:{c}${e},"{x}")')
    s.cell(i,6,'score is 0' if k=='swi' else f'=AVERAGEIFS({q}J$2:J${e},{q}B$2:B${e},A{i})').number_format='0.0%'
    for j,x in enumerate(('win','tie','lose'),7): s.cell(i,j,f'=COUNTIFS({q}B$2:B${e},A{i},{q}G$2:G${e},"{x}")')
t=5+len(G); s.cell(t,1,'All')
for j in (2,3,4,5,7,8,9): s.cell(t,j,f'=SUM({L(j)}5:{L(j)}{t-1})')
s.cell(t,6,f'=AVERAGE({q}J2:J{e})').number_format='0.0%'
for row in s.iter_rows(min_row=5,max_row=t,max_col=9):
    for a in row: a.font=bold if a.row==t else norm; a.alignment=Alignment(horizontal='left' if a.column==1 else 'center')
for j in range(1,10): s.cell(t,j).border=Border(top=Side(style='thin'))
N=['How the runs were made','896 runs: every problem 5 times at 10 s and 3 times at 60 s, one core each (Intel Xeon 2.3 GHz). The typical run is the middle one.',
'Every plan was accepted by DISPLIB\'s own checker (version 0.3).','The settings were fixed before the runs and are the same everywhere. Two 10 s runs on swi_9 took 10.5 and 10.8 s.','',
'What the others used','Contest entries (DISPLIB website): up to 8 threads and 10 minutes per problem.','Stärk et al. 2026 (ATMOS): Gurobi, 10 cores. Up to 9 minutes on the open cases; 58 of the 72 proven cases in under 10 s.','Fuchs et al. 2026 (ETH Zurich): Gurobi, 8 cores, 10 minutes and 1 hour.','',
'What to keep in mind','72 problems have a proven best score, so a tie is the best possible result there.','None of the problems is new to us. Norway and Wabtec were used in earlier tests. Siemens and Swiss were used in short trial runs while support was built.',
'The Siemens and Swiss problems needed new code, because one step can hold several tracks. The steps and settings of the method stayed the same.','For Swiss, the new code also handles fixed route costs, chooses a first order that respects connections, and tries again if the first plan is not ready.',
'In Norway 5, one parked train causes most of the score in every plan. This makes the gap look smaller than it is.','Newer scores may exist that we did not find. Searched on 26 December 2026.','"Version of 23 Dec" is an earlier version of our program with another first stage. It was run once per Wabtec problem as a cross-check.','',
'Sources','https://displib.github.io/','https://drops.dagstuhl.de/storage/01oasics/oasics-vol147-atmos2026/OASIcs.ATMOS.2026.6/OASIcs.ATMOS.2026.6.pdf','https://www.research-collection.ethz.ch/server/api/core/bitstreams/ac120b34-4220-4888-833a-43a603bacb2d/content']
n.column_dimensions['A'].width=120
for i,x in enumerate(N,1):
    a=n.cell(i,1,x); a.font=bold if x in('How the runs were made','What the others used','What to keep in mind','Sources') else norm; a.alignment=Alignment(wrap_text=True,vertical='top')
for w in W: w.sheet_view.showGridLines=False
W.save('/tmp/w/SPRINT-Rail on DISPLIB.xlsx')
