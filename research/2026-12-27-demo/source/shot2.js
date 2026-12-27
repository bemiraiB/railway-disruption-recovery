const {chromium}=require('/opt/node-tools/node_modules/playwright');const http=require('http'),fs=require('fs');
const mt={html:'text/html',js:'text/javascript',json:'application/json',css:'text/css'};
const s=http.createServer((q,r)=>{const f='page'+(q.url=='/'?'/index.html':q.url.split('?')[0]);if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mt[f.split('.').pop()]});r.end(fs.readFileSync(f))}).listen(8123,async()=>{
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
const open=async(n,w,h,dark,hash='')=>{const p=await b.newPage({viewport:{width:w,height:h},colorScheme:dark?'dark':'light'});p.on('console',m=>m.type()=='error'&&!/404/.test(m.text())&&console.log(n,m.text()));p.on('pageerror',e=>console.log(n,'ERR',e.stack));await p.goto('http://localhost:8123/'+hash);return p};
const story=async(n,w,h,dark)=>{const p=await open(n,w,h,dark);await p.waitForTimeout(9500);await p.screenshot({path:n+'1.png'});
 for(const [i,wait] of [[1,7000],[2,11000],[3,11000],[4,9000]]){await p.click(`#steps li:nth-child(${i+1}) button`);await p.waitForTimeout(wait);await p.screenshot({path:n+(i+1)+'.png'});console.log(n,i+1,(await p.innerText('#caption')).replace(/\n+/g,' | '))}
 console.log(n,'overflow',await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth));await p.close()};
const room=async(n,w,h,dark)=>{const p=await open(n,w,h,dark,'#control-room');await p.waitForFunction(()=>/less|worse|No diff/.test(document.getElementById('verdict').textContent),null,{timeout:40000});await p.waitForTimeout(3000);
 await p.click('#play');await p.click('#graph-1',{position:{x:Math.round((w>700?.45:.6)*(await p.evaluate(()=>document.getElementById('graph-1').clientWidth))),y:120}});await p.selectOption('#other','published');await p.waitForTimeout(7500);console.log(n,await p.innerText('#picked'),await p.innerText('#results'),'overflow',await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth));await p.screenshot({path:n+'.png',fullPage:true});
 await p.click('#random');await p.waitForTimeout(8000);console.log(n,'random:',await p.innerText('#verdicttext'));await p.close()};
await Promise.all([story('st',1366,768,false),room('rm',1366,768,false),story('ph',390,844,true)]);await room('rp',390,844,false);
await b.close();s.close()});
