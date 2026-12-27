const E=require('./page/engine.js'),fs=require('fs'),cp=require('child_process');const W={1:16,2:8,3:4,4:1};
const L=JSON.parse(fs.readFileSync('page/line.json'));let r=4242;const rnd=()=>(r=(r*48271)%2147483647)/2147483647;const R=[],jobs=[];
fs.mkdirSync('cd',{recursive:true});
while(R.length<40){const t=Math.floor(rnd()*L.trains.length),p=L.trains[t].plan,at=Math.floor((p[1][1]+(.2+.5*rnd())*(p.at(-1)[1]-p[1][1]))/60)*60;if(at<30000||at>57600)continue;
 const k=E.operationAt(L.trains[t],at),tr=L.tracks[L.trains[t].ops[p[k][0]][2]];if(!tr.includes('-'))continue;const mins=60,C=E.buildCase(L,t,at,3600),j=R.length;
 for(const f in C.files)fs.writeFileSync('cd/'+j+f.replace('case',''),C.files[f]);R.push({t,at,tr,C,keep:sc(C,E.keepOrder(C))});jobs.push([j,'sprint'],[j,'rules'])}
function sc(C,ev){const k=E.checkPlan(C,ev);if(k.error)return k.error;const l=k.late.map(x=>x/60);return `${Math.round(l.reduce((x,y,n)=>x+y*W[C.trains[n].cls],0))}/${l.filter(x=>x>15).length}/${l.filter(x=>x>1).length}`}
let q=0;const next=()=>{if(q>=jobs.length)return;const [j,m]=jobs[q++],d='cd/'+j,o=d+m;const a=m=='rules'?['./controller',[d+'.txt',o,d+'.classes','solver/config/india.priority','order=class','defect=1','limit=1800']]:['./solve',[d+'.txt',o,'seed=0','seconds=4','timetable_file='+d+'.order',...'method=mix first_mix_share=0.05 mix_share=0.4 chart=1 order=0.3 switch=0.005 priority=solver/config/india.priority'.split(' '),'classes='+d+'.classes']];
 cp.execFile(a[0],a[1],()=>{R[j][m]=sc(R[j].C,JSON.parse(fs.readFileSync(o)).events);next()})};for(let k=0;k<4;k++)next();
process.on('exit',()=>{const v=R.map(x=>[1-parseInt(x.sprint)/Math.min(parseInt(x.keep),parseInt(x.rules)),L.trains[x.t].no]).sort((a,b)=>a[0]-b[0]);console.log(v.map(z=>z[1]+' '+(100*z[0]).toFixed(0)).join(', '),'median',(v[19][0]+v[20][0])/2)});
