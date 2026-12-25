const {chromium}=require('/opt/node-tools/node_modules/playwright');const U='http://localhost:8127';
const lance=v=>chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-video-capture=/tmp/'+v+'.y4m'],proxy:{server:process.env.HTTPS_PROXY,bypass:'localhost'}});
(async()=>{const b=await lance('medecin'),b2=await lance('patiente');
const ouvre=async(b,v)=>{const p=await (await b.newContext({viewport:v,deviceScaleFactor:2,permissions:['camera','microphone']})).newPage();const w=(t=600)=>p.waitForTimeout(t);
 return{p,w,sh:(n,o={})=>p.screenshot({path:'img/'+n+'.png',...o}),a:async(x,d)=>{await p.locator(d?`[data-a="${x}"][data-d="${d}"]`:`[data-a="${x}"]`).first().click();await w()},vue:async v=>{await p.click(`a[href="#${v}"]`);await w()},
 coupe:(s,n)=>p.locator(s).first().evaluate(e=>{const r=e.getBoundingClientRect();return{x:r.x-4,y:r.y-4,width:r.width+20,height:r.height+20}}).then(clip=>p.screenshot({path:'img/'+n+'.png',clip}))}};
const m=await ouvre(b,{width:1440,height:900}),{p,w,sh,a}=m,papier=n=>m.coupe('.papier',n);
await p.goto(U);await w(1200);await sh('accueil');await a('ouvrir');
await a('entrer','labo');await m.vue('imagerie');await a('images');await w(700);await p.fill('[name=compte_rendu]','Cœur de taille normale. Pas d’anomalie des poumons.');await p.click('form[data-f=cr] button');await w(6000);await p.evaluate(()=>scrollTo(0,0));await sh('imagerie');
await a('sortir');await a('entrer','medecin');await p.locator('[data-a=dossier][data-d="IPP-1001"]').first().click();await w();await a('prescrire');await p.selectOption('dialog [data-m=code]','AMOX1G');await w(700);await m.coupe('dialog','allergie');await p.keyboard.press('Escape');await w();
const q=await ouvre(b2,{width:1000,height:800});await q.p.goto(U);await q.w(900);await q.a('ouvrir');await q.a('entrer','patient');await q.a('salle');await q.p.check('#oui');await q.a('entrersalle');
await m.vue('agenda');await a('salle');await a('entrersalle');await p.waitForFunction(()=>document.querySelector('#distant')?.videoWidth>0,null,{timeout:25000});await q.p.fill('#ecrire input','Bonjour docteur');await q.p.click('#ecrire button');await w(5000);await sh('salle');await b2.close();
await a('sortir');await a('entrer','admission');await m.vue('accords');await sh('accords');
await a('sortir');await a('entrer','facturation');const id=await p.locator('.pile button',{hasText:'Mohammed'}).first().getAttribute('data-d');await a('choisir',id);
await sh('feuilles');await papier('p1');await a('date','2027-02-01');await w(4600);await a('brut',id);await w(400);await papier('p2');await a('emettre',id);await w(400);await papier('p3');
await a('sortir');await a('entrer','direction');await a('date','2027-01-29');await w(4600);await sh('pilotage');
await a('sortir');await p.setViewportSize({width:390,height:780});await a('entrer','patient');await a('langue');await sh('arabe');
await b.close()})().catch(e=>{console.log(e);process.exit(1)})
