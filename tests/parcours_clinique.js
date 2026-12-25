// Imagerie, ordonnance, accord préalable et téléconsultation à deux navigateurs : node tests/parcours_clinique.js [adresse]
const { chromium } = require('playwright'), fs = require('fs');
const U = process.argv[2] || 'http://localhost:8000', D = require('os').tmpdir() + '/jisr/';
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] }), err = [];
  let total = 0, ko = 0;
  const T = (n, v) => { total++; if (!v) ko++; console.log(v ? 'OK' : 'KO', n) };
  const ouvrir = async () => {
    const c = await b.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true, permissions: ['camera', 'microphone'] }), p = await c.newPage();
    p.on('pageerror', e => err.push(e.message)); p.on('console', m => m.type() == 'error' && !m.text().includes('400') && err.push(m.text().slice(0, 200)));
    const w = (t = 500) => p.waitForTimeout(t);
    return { p, w, a: async (x, d) => { await p.locator(d ? `[data-a="${x}"][data-d="${d}"]` : `[data-a="${x}"]`).first().click(); await w() }, has: async t => (await p.innerText('body')).includes(t), vue: async v => { await p.click(`a[href="#${v}"]`); await w() },
      async role(r) { if (await p.$('[data-a=sortir]')) await this.a('sortir'); await this.a('entrer', r); await w(300) }, photo: n => p.screenshot({ path: D + n + '.png' }) };
  };
  const m = await ouvrir(), { p } = m;
  await p.goto(U); await m.w(1200); await m.a('ouvrir'); await m.w(900);
  const code = await (await p.waitForFunction(() => localStorage.jisr)).jsonValue();

  // Imagerie
  await m.role('labo'); await m.vue('imagerie'); T('demande d’imagerie reçue', await m.has('Radiographie du thorax'));
  await m.a('images'); await m.w(400); T('image ouverte', await m.has('OUAZZANI^Karim'));
  const clair = await p.evaluate(() => { const c = document.querySelector('#ecran'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; return new Set(d).size });
  T('image dessinée', clair > 100);
  await p.fill('[name=compte_rendu]', 'Cœur de taille normale. Pas d’anomalie des poumons.'); await p.click('form[data-f=cr] button'); await m.w(); T('compte rendu', await m.has('Compte rendu transmis'));
  await p.click('#ecran', { position: { x: 120, y: 200 } }); await p.click('#ecran', { position: { x: 380, y: 200 } }); T('mesure', /Distance : \d+ mm/.test(await p.innerText('#distance'))); await m.photo('imagerie');
  const [f] = await Promise.all([p.waitForEvent('download'), p.click('[data-a=dcm]')]); const o = fs.readFileSync(await f.path()); T('fichier DICOM', o.subarray(128, 132).toString() == 'DICM');

  // Ordonnance et allergie
  await m.role('medecin'); await p.locator('[data-a=dossier][data-d="IPP-1003"]').first().click(); await m.w(); T('le médecin lit le compte rendu', await m.has('Cœur de taille normale'));
  await p.locator('[data-a=imager]').first().click(); await m.w(200); await p.selectOption('dialog [name=code]', 'IRM'); await p.fill('dialog [name=indication]', 'Céphalées'); await p.click('dialog button.p'); await m.w(); T('IRM demandée', await m.has('IRM cérébrale'));
  await m.vue('consultations'); await p.locator('[data-a=dossier][data-d="IPP-1001"]').first().click(); await m.w(); await p.locator('[data-a=prescrire]').first().click(); await m.w(200);
  await p.selectOption('dialog [data-m=code]', 'AMOX1G'); await m.w(); T('allergie bloquée', await m.has('allergique à la pénicilline') && await p.isDisabled('dialog button.p')); await m.photo('allergie');
  await p.selectOption('dialog [data-m=code]', 'LEVO50'); await p.fill('dialog [data-m=posologie]', '1 comprimé le matin à jeun'); await p.fill('dialog [data-m=jours]', '90'); await m.w(400); await p.click('dialog button.p'); await m.w(900);
  T('ordonnance signée', await m.has('Lévothyroxine') && await m.has('Signature et cachet')); await m.photo('ordonnance');

  // Accord préalable
  await m.role('admission'); await m.vue('patients'); await p.fill('[name=q]', 'CHRAIBI'); await p.click('#chercher button'); await m.w(); await m.a('admettre'); await p.selectOption('dialog [name=type]', 'HOSPITALISATION'); await p.fill('dialog [name=jours]', '4'); await p.fill('dialog [name=motif]', 'Bilan'); await p.click('dialog button.p'); await m.w();
  await m.vue('accords'); T('séjour sans accord', await m.has('Aucun accord pour cette hospitalisation')); await m.photo('accords');
  await p.locator('[data-a=accord][data-d]:not([data-d=""])').first().click(); await m.w(300); await p.click('dialog button.p'); await m.w(700); T('accord obtenu', await m.has('La CNSS donne son accord'));

  // Téléconsultation
  const q = await ouvrir(); await q.p.goto(U); await q.w(900); await q.a('rejoindre'); await q.p.fill('dialog [name=code]', code); await q.p.click('dialog button.p'); await q.w(900); await q.role('patient');
  T('ordonnance visible par la patiente', await q.has('Lévothyroxine')); await q.a('salle'); await q.a('entrersalle'); T('consentement exigé', await q.has('L’accord du patient est nécessaire'));
  await m.role('medecin'); await m.vue('agenda'); await m.a('salle'); await m.a('entrersalle'); await q.p.check('#oui'); await q.a('entrersalle');
  const lie = x => x.p.waitForFunction(() => { const v = document.querySelector('#distant'); return v?.classList.contains('la') && v.videoWidth > 0 }, null, { timeout: 25000 }).then(() => true, () => false);
  T('vidéo du médecin vers la patiente', await lie(q)); T('vidéo de la patiente vers le médecin', await lie(m));
  await q.p.fill('#ecrire input', 'Bonjour docteur'); await q.p.click('#ecrire button'); await m.w(2500); T('message reçu', await m.has('Bonjour docteur')); await m.photo('salle'); await q.photo('salle_patiente');
  await m.a('terminer'); await m.w(700); T('consultation ouverte', await m.has('Téléconsultation : Renouvellement')); await q.w(2500); T('salle fermée', await q.has('terminée'));

  // Téléphone
  await p.setViewportSize({ width: 390, height: 844 });
  for (const [r, vues] of [['labo', ['imagerie']], ['admission', ['accords']], ['medecin', ['consultations']]]) { await m.role(r); for (const v of vues) { await m.vue(v); T('largeur ' + v, await p.evaluate(() => document.documentElement.scrollWidth) <= 391) } }
  await m.role('labo'); await m.vue('imagerie'); await p.locator('[data-a=image]').first().click(); await m.w(900); T('largeur image', await p.evaluate(() => document.documentElement.scrollWidth) <= 391); await m.photo('m_image');
  await p.goto(U + '/outils.html'); await m.w(500); T('page des outils', await m.has('DICOM'));
  console.log(`${total - ko} contrôles réussis sur ${total}`, 'erreurs', err); await b.close(); process.exit(ko || err.length ? 1 : 0);
})().catch(e => { console.log('ARRET', e.message.slice(0, 600)); process.exit(1) });
