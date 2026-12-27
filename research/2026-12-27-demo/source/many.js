// 36 random stops on the demo line; plans written out for the Python checker of the project
const E=require('./page/engine.js'),fs=require('fs'),cp=require('child_process');const W={1:16,2:8,3:4,4:1};
const L=JSON.parse(fs.readFileSync('page/line.json'));let r=99;const rnd=()=>(r=(r*48271)%2147483647)/2147483647;const jobs=[],R=[];
for(let j=0;j<36;j++){const t=Math.floor(rnd()*L.trains.length),p=L.trains[t].plan,at=Math.floor(p[1][1]+60+rnd()*(p.at(-1)[1]-p[1][1]-120));const mins=[30,60,90,120][j%4],C=E.buildCase(L,t,at,60*mins);R.push({t,at,mins,C});
 const d='chk/'+j;for(const f in C.files)fs.writeFileSync(d+f.replace('case',''),C.files[f]);
 fs.writeFileSync(d+'.case.json',JSON.stringify({trains:C.trains.map(x=>x.ops.map(o=>({start_lb:o[0],min_duration:o[1],successors:o.slice(3),...(o[2]>=0?{resources:[{resource:'t'+o[2]}]}:{})}))),objective:C.trains.map((x,i)=>({train:i,operation:x.ops.length-1,threshold:x.due,coeff:W[x.cls]}))}));
 for(const m of ['sprint','rules'])jobs.push([j,m]);
 const ev=E.keepOrder(C);R[j].keep=sc(C,ev);fs.writeFileSync(d+'.keep.out',JSON.stringify({events:ev}))}
function sc(C,ev){const k=E.checkPlan(C,ev);return k.error||Math.round(k.late.reduce((x,y,n)=>x+y*W[C.trains[n].cls],0)/60)}
let q=0;const next=()=>{if(q>=jobs.length)return;const [j,m]=jobs[q++],d='chk/'+j,o=`${d}.${m}.out`;
 const a=m=='rules'?['./controller',[d+'.txt',o,d+'.classes','solver/config/india.priority','order=class','defect=1','limit=1800']]:['./solve',[d+'.txt',o,'seed=0','seconds=5','timetable_file='+d+'.order',...'method=mix first_mix_share=0.05 mix_share=0.4 chart=1 order=0.3 switch=0.005 priority=solver/config/india.priority'.split(' '),'classes='+d+'.classes']];
 cp.execFile(a[0],a[1],(e,so,se)=>{try{R[j][m]=sc(R[j].C,JSON.parse(fs.readFileSync(o)).events)}catch(x){R[j][m]='FAIL '+so+se}next()})};for(let k=0;k<4;k++)next();
process.on('exit',()=>{let w=0,t=0,l=0;for(const x of R){const b=Math.min(x.keep,isNaN(x.rules)?1e9:x.rules);if(x.sprint<b)w++;else if(x.sprint==b)t++;else l++;console.log(L.trains[x.t].no,(x.at/3600).toFixed(1),x.mins,'keep',x.keep,'rules',x.rules,'sprint',x.sprint)}console.log('win/tie/loss vs better',w,t,l)});
