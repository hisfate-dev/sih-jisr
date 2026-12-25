const {chromium}=require('/opt/node-tools/node_modules/playwright');const fs=require('fs');const U='http://localhost:8127';
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox'],proxy:{server:process.env.HTTPS_PROXY,bypass:'localhost'}});
const p=await b.newPage({viewport:{width:1440,height:900},deviceScaleFactor:2});const w=(t=600)=>p.waitForTimeout(t),sh=(n,o={})=>p.screenshot({path:'img/'+n+'.png',...o});
const a=async(x,d)=>{await p.click(d?`[data-a="${x}"][data-d="${d}"]`:`[data-a="${x}"]`);await w()};
await p.goto(U);await w(1200);await sh('accueil');await a('ouvrir');
await a('entrer','facturation');const id=await p.locator('.pile button',{hasText:'Mohammed'}).first().getAttribute('data-d');await a('choisir',id);
const papier=n=>p.locator('.papier').evaluate(e=>{const r=e.getBoundingClientRect();return{x:r.x-4,y:r.y-4,width:r.width+20,height:r.height+20}}).then(clip=>sh(n,{clip}));
await sh('feuilles');await papier('p1');await a('date','2027-02-01');await w(4600);await a('brut',id);await w(400);await papier('p2');await a('emettre',id);await w(400);await papier('p3');
await a('sortir');await a('entrer','direction');await a('date','2027-01-29');await w(4600);await sh('pilotage');
await a('sortir');await p.setViewportSize({width:390,height:780});await a('entrer','patient');await a('langue');await sh('arabe');
const m=await b.newPage({viewport:{width:960,height:1080},deviceScaleFactor:2});await m.setContent('<style>body{margin:0}</style>'+fs.readFileSync('img/mur.svg','utf8'));await m.screenshot({path:'img/mur.png'});
await b.close()})()
