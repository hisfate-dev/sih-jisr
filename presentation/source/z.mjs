import fs from 'fs';
fs.copyFileSync('/home/user/sih-jisr/public/zellige.js','/home/user/deck3/zellige.mjs');
const {zellige,dessin,pieces}=await import('/home/user/deck3/zellige.mjs');
const P=(nom,prenom,date_naissance,cin)=>({nom,prenom,date_naissance,cin});
const paires=[[P('EL IDRISSI','Mohammed','1961-09-02','ZZ100002'),P('IDRISSI','Mohamed','1961-09-02','ZZ100002'),99],[P('TAZI','Imane','2004-11-30','ZZ100005'),P('TAZI','Imane','2004-11-03','ZZ100005'),75],[P('OUAZZANI','Karim','1990-06-25','ZZ100003'),P('OUAZZANI','Karim','1983-02-11','ZZ200413'),25]];
const out={paires:paires.map(([a,b,s])=>[zellige(a,150),zellige(b,150,a),s]),grand:zellige(paires[0][0],520)};
// tuile de progression : k pièces posées sur 13, étoile puis pétales puis coins
out.prog=[...Array(14)].map((_,k)=>{let n=0;const ordre=(g,i)=>g=='centre'?0:g=='petales'?1+i:9+i;
 return [0,1].map(sombre=>`<svg class="tuile" width="112" height="112" viewBox="0 0 100 100" data-alt="decorative">${dessin((g,i)=>ordre(g,i)<k?`fill="${g=='centre'?'#f3a81c':g=='coins'?(sombre?'#6fc3a6':'#10243e'):(i%2?'#c4472b':'#0a7d5a')}"${sombre?' stroke="#fff" stroke-width="1.5"':''}`:`fill="none" stroke="${sombre?'#ffffff99':'#a9b7c9'}" stroke-width="1.5"`)}</svg>`)});
function mur(W,H,coul){let s='';for(let y=0;y<H;y++)for(let x=0;x<W;x++){const c=coul(x,y);s+=`<g transform="translate(${x*120} ${y*120}) scale(1.2)">${dessin((g,i)=>`fill="${g=='centre'?'#f3a81c':c[g=='coins'?1:i%2?2:0]}"`)}</g>`}return `<svg xmlns="http://www.w3.org/2000/svg" width="${W*120}" height="${H*120}"><rect width="100%" height="100%" fill="#e6edf6"/>${s}</svg>`}
const B=['#c4472b','#8f2f1a','#e98c6f'],V=['#0a7d5a','#07513b','#6fc3a6'];
fs.writeFileSync('img/mur.svg',mur(8,9,(x,y)=>x+y*0.5<6?B:V));
fs.writeFileSync('z.json',JSON.stringify(out));
