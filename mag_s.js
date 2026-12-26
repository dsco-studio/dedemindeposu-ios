// Magaza sahneleri: node mag.js <derleme> <plan.json>. Sahne bir kez kurulur (sanal saat), sonra zaman durur (0 ms adim); her boy ve dilde cekilir.
// sahne.tekrar: her boy ve dilde yeniden yapilan adimlar (acik pencereyi yeniden acmak icin)
// plan: {cik, boylar:{ad:[w,h,dsf,ust,alt]}, diller:[..], bas:[adimlar], sahneler:[{ad, adim:[..], boylar?:[..]}]}
const {chromium}=require('/opt/npm-tools/node_modules/playwright'); const http=require('http'),fs=require('fs'),path=require('path');
(async()=>{ const kok=process.argv[2], S=JSON.parse(fs.readFileSync(process.argv[3])); const tip={'.html':'text/html','.js':'text/javascript','.wasm':'application/wasm','.css':'text/css'}; const T0=Date.now(), sn=()=>((Date.now()-T0)/1000).toFixed(0)+' sn';
 const s=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]); if(u==='/') u='/index.html'; fs.readFile(path.join(kok,u),(e,d)=>{if(e){r.writeHead(404);r.end();return;} if(u==='/index.html') d=Buffer.from(d.toString().replace(/createUnityInstance\(/g,'window.__cu(').replace('<head>','<head><script>window.__cu=function(...a){const r=createUnityInstance(...a); r.then(i=>{window.__u=i;}); return r;}</script>')); r.writeHead(200,{'content-type':tip[path.extname(u)]||'application/octet-stream','content-length':d.length}); r.end(d);})}).listen(0); const po=s.address().port;
 const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking','--disable-sync','--mute-audio','--autoplay-policy=no-user-gesture-required']});
 const kur=S.kur||[430,932], FPS=30; const p=await b.newPage({viewport:{width:kur[0],height:kur[1]},deviceScaleFactor:1,userAgent:'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'}); const cdp=await p.context().newCDPSession(p); let W=kur[0],H=kur[1];
 const log=[]; p.on('console',m=>{const t=m.text(); log.push(t); if(/error|exception|HATA|KOMUT\?/i.test(t)&&!/GPU stall|ReadPixels|EXT_|WEBGL_/.test(t)&&log.filter(x=>x===t).length<3) console.log('K',t.slice(0,300));});
 await p.addInitScript(sabit=>{ const raf=window.requestAnimationFrame.bind(window), pn=performance.now.bind(performance), dn=Date.now; window.__v=0; window.__vt=0; window.__q=[]; let t0=0,d0=0; if(!sabit){ performance.now=()=>window.__v?t0+window.__vt:pn(); Date.now=()=>window.__v?Math.floor(d0+window.__vt):dn(); }   // sabit saatte tarayici saatine dokunulmaz: oyunun suresi yalniz cizilen kare sayisidir
   window.requestAnimationFrame=cb=>{ if(window.__v){ window.__q.push(cb); return 1; } return raf(t=>{ if(window.__v) window.__q.push(cb); else cb(t); }); }; window.__basla=()=>{ t0=pn(); d0=dn(); window.__v=1; }; window.__c=0; { const P=WebGL2RenderingContext.prototype; for(const k of ['drawElementsInstanced','drawElements','drawArrays','drawArraysInstanced']){ const o=P[k]; P[k]=function(...a){ window.__c++; return o.apply(this,a); }; } }   // cizim sayisi: oyunun gercekten kare cizdigi adim
   window.__adim=(ms,ciz)=>{ window.__vt+=ms; const q=window.__q,c0=window.__c; window.__q=[]; for(const c of q) c(performance.now()); return ciz?window.__c-c0:q.length; };
   document.addEventListener('DOMContentLoaded',()=>{const st=document.createElement('style');st.textContent='#unity-container{width:100vw!important;height:100vh!important}';document.body.appendChild(st);}); },!!S.sabit);
 await p.goto('http://localhost:'+po+'/index.html'+(S.sorgu||'?test=1'),{waitUntil:'load',timeout:120000}); fs.mkdirSync(S.cik,{recursive:true}); let v=false, sab=false;
 const adim=async(n,ms=1000/FPS)=>{ if(!v){ await p.evaluate(()=>window.__basla()); v=true; await p.waitForTimeout(250);} for(let i=0;i<n;i++){ let m0=ms; for(let d=0;d<900;d++){ if(await p.evaluate(([m,c])=>window.__q.length?window.__adim(m,c):0,[m0,!!S.sabit&&sab])) break; if(S.sabit&&sab) m0=0; await p.waitForTimeout(S.sabit&&sab?12:40); } } };   // kare hazir degilse bekle: bos adim sayilmasin
 const yol=(P,u)=>{ const q=u*(P.length-1),j=Math.min(P.length-2,Math.floor(q)),f=q-j; return [(P[j][0]+(P[j+1][0]-P[j][0])*f)*W,(P[j][1]+(P[j+1][1]-P[j][1])*f)*H]; };
 const komut=c=>p.evaluate(c=>window.__u&&window.__u.SendMessage('Sinama','Komut',c),c);
 const boy=async(w,h,d)=>{ W=w;H=h; await cdp.send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:d,mobile:true}); };
 const yap=async a=>{ const [k,...x]=a;
   if(k==='yukle'){ await p.waitForFunction(()=>!!window.__u,null,{timeout:180000}); await p.waitForTimeout(x[0]); }
   else if(k==='git') await adim(Math.round(x[0]*FPS));
   else if(k==='ilerle') await adim(x[0],x[1]);
   else if(k==='komut') await komut(x[0]);
   else if(k==='tik'){ await p.mouse.move(x[0]*W,x[1]*H); await p.mouse.down(); await adim(3); await p.mouse.up(); await adim(2); }
   else if(k==='surt'){ const P=x[0],n=Math.max(2,Math.round(x[1]*FPS)); await p.mouse.move(...yol(P,0)); await p.mouse.down(); await adim(1); for(let i=1;i<=n;i++){ await p.mouse.move(...yol(P,i/n)); await adim(1);} if(!x[2]){ await p.mouse.up(); await adim(1);} }
   else if(k==='birak'){ await p.mouse.up(); await adim(1); } };
 for(const a of S.bas) await yap(a); if(S.sabit){ for(let i=0;i<400&&!log.some(t=>t.includes('KOMUT|sabit 1'));i++){ await komut('sabit 1'); await adim(3); await p.waitForTimeout(100); } if(!log.some(t=>t.includes('KOMUT|sabit 1'))) throw new Error('sinama nesnesi yok'); sab=true; await adim(3); } console.log('hazir',sn());   // sabit: oyunda her kare tam 1/30 sn (git suresi = oyun suresi, makine hizindan bagimsiz)
 for(const sh of S.sahneler){ try{
   await boy(...(sh.kur||kur),1); await komut('kenar '+(sh.kenar!==undefined?sh.kenar:S.kenar||0)+' 0'); if(!S.dilsiz){ await komut('dil '+S.diller[0]); await adim(2); }
   for(const a of sh.adim) await yap(a); if(S.sabit) await komut('dondur 1');
   for(const ad of (sh.boylar||Object.keys(S.boylar))){ const [w,h,d,ust=0,alt=0]=S.boylar[ad]; await boy(w,h,d); await p.waitForTimeout(400); await adim(3,.01); await komut(`kenar ${sh.ust&&sh.ust[ad]!==undefined?sh.ust[ad]:ust} ${alt}`); await adim(9,.01);
     for(const l of S.diller){ if(!S.tekdil){ await komut('dil '+l); await adim(3,.01); } for(const a of (sh.tekrar||[])) await yap(a); if(sh.tekrar) await adim(2,.01); { const r=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:94,captureBeyondViewport:false}); fs.writeFileSync(path.join(S.cik,`${ad}_${l}_${sh.ad}.jpg`),Buffer.from(r.data,'base64')); } } }
   await p.mouse.up(); if(S.sabit) await komut('dondur 0'); console.log(sh.ad,sn());
 }catch(e){ console.log('HATA',sh.ad,String(e).slice(0,300)); } }
 fs.writeFileSync(path.join(S.cik,'konsol.txt'),log.join('\n')); await b.close(); s.close(); process.exit(0); })();
