"""bench2.py CASES_DIR OUT CORES SECONDS:SEED,.. NAME=options ...  (lock files; timetable used when CASE.order exists)"""
import json,os,pathlib,random,subprocess,sys,threading
folder,out=map(pathlib.Path,sys.argv[1:3]);(out/'claim').mkdir(parents=True,exist_ok=True)
M=dict(a.split('=',1) for a in sys.argv[5:])
jobs=[(c.stem,m,*map(int,t.split(':'))) for t in sys.argv[4].split(',') for c in sorted(folder.glob('*.txt')) for m in M]
random.Random(1).shuffle(jobs);lock=threading.Lock()
def work(core):
    for case,m,sec,seed in jobs:
        n=f'{case}.{m}.{sec}.{seed}'
        try: os.close(os.open(out/'claim'/n,os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        t=folder/f'{case}.order'
        r=subprocess.run(['taskset','-c',core,'./solve_frozen',f'{folder}/{case}.txt',f'{out}/{n}.json',f'seed={seed}',f'seconds={sec}',*([f'timetable_file={t}'] if t.exists() else []),*M[m].split()],capture_output=True,text=True)
        row={'case':case,'method':m,'limit':sec,'seed':seed,**(json.loads(r.stdout) if r.stdout else {'error':r.stderr or str(r.returncode)})}
        with lock,open(out/'runs.jsonl','a') as f: f.write(json.dumps(row)+'\n')
T=[threading.Thread(target=work,args=(c,)) for c in sys.argv[3].split(',')];[t.start() for t in T];[t.join() for t in T];print('done')
