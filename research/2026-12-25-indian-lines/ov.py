# Fetch rail segments in India from Overture by row-group statistics over HTTPS range reads.
import re,sys,io,time,requests,pyarrow.parquet as pq,pyarrow as pa,pyarrow.compute as pc
from concurrent.futures import ThreadPoolExecutor
B="https://overturemaps-us-west-2.s3.amazonaws.com/"; P=sys.argv[1]; T=sys.argv[2]
keys=[];tok=None
while True:
    r=requests.get(B,params={"list-type":2,"prefix":P,**({"continuation-token":tok} if tok else {})}).text
    keys+=[(k,int(s)) for k,s in re.findall(r"<Key>(.*?)</Key>.*?<Size>(\d+)</Size>",r)]
    m=re.search(r"<NextContinuationToken>(.*?)<",r)
    if not m:break
    tok=m[1]
class F(io.RawIOBase):
    def __init__(s,k,n): s.k=k;s.n=n;s.p=0;s.s=requests.Session()
    def readable(s):return True
    def seekable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0): s.p=o if w==0 else (s.p+o if w==1 else s.n+o);return s.p
    def read(s,n=-1):
        if n<0:n=s.n-s.p
        if n==0:return b''
        for a in range(6):
            try:
                r=s.s.get(B+s.k,headers={"Range":f"bytes={s.p}-{s.p+n-1}"},timeout=120)
                if r.status_code==206 and len(r.content)==min(n,s.n-s.p):break
            except requests.RequestException:pass
            time.sleep(2**a)
        else: raise IOError(s.k)
        s.p+=len(r.content);return r.content
    def readinto(s,b): d=s.read(len(b));b[:len(d)]=d;return len(d)
def job(kn):
    f=pq.ParquetFile(F(*kn),pre_buffer=True);sch=f.schema
    ix={sch.column(i).path:i for i in range(len(sch))}
    st=ix['subtype'] if T=='rail' else None
    out=[];tot=0
    for g in range(f.metadata.num_row_groups):
        rg=f.metadata.row_group(g);s=lambda p:rg.column(ix[p]).statistics
        if s('bbox.xmin').min>97.5 or s('bbox.xmax').max<68 or s('bbox.ymin').min>36 or s('bbox.ymax').max<6:continue
        if st is not None:
            q=rg.column(st).statistics
            if q and (q.min>'rail' or q.max<'rail'):continue
        tot+=1
        sub=f.read_row_group(g,columns=['subtype','bbox']) if st is not None else f.read_row_group(g,columns=['bbox'])
        b=sub['bbox'].combine_chunks()
        m=pc.and_(pc.and_(pc.greater(pc.struct_field(b,'xmin'),68),pc.less(pc.struct_field(b,'xmax'),97.5)),pc.and_(pc.greater(pc.struct_field(b,'ymin'),6),pc.less(pc.struct_field(b,'ymax'),36)))
        if st is not None:m=pc.and_(m,pc.equal(sub['subtype'].combine_chunks(),'rail'))
        if pc.sum(m).as_py():
            cols=['id','geometry','class','names','connectors','rail_flags','sources']
            out.append(f.read_row_group(g,columns=cols).filter(m))
    return kn[0][-60:-40],f.metadata.num_row_groups,tot,(pa.concat_tables(out) if out else None)
res=[];t=time.time()
with ThreadPoolExecutor(8) as ex:
    for k,n,tot,x in ex.map(job,keys):
        print(k,n,tot,x.num_rows if x else 0,round(time.time()-t),flush=True)
        if x: res.append(x)
pq.write_table(pa.concat_tables(res),sys.argv[3])
