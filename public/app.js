import { zellige, dessin, hacher } from './zellige.js';

import { brancher } from './clinique.js';
const $ = s => document.querySelector(s), app = $('#app'), dlg = $('#dlg');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const jour = s => s ? new Date(s.slice(0, 10) + 'T12:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }).replace(/^1 /, '1er ') : '';
const court = s => s ? s.slice(0, 10).split('-').reverse().join('/') : '';
const dh = n => (n ?? 0).toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' DH';
const nb = n => String(n).replace('.', ',');
const tag = (t, c = '') => `<span class="tag ${c}">${esc(t)}</span>`;
const org = g => g ? tag(g, g) : tag('Aucun organisme', 'ko');
const statut = s => tag(s, { 'Acceptée': 'ok', 'Rejetée': 'ko', 'À envoyer': 'y', 'Prévu': 'y', 'Venu': 'ok' }[s]);
const btn = (a, t, d = '', c = '') => `<button type="button" class="${c}" data-a="${a}" data-d="${esc(d)}">${t}</button>`;
const tete = (t, s, a = '') => `<div class="tete"><div><h1>${t}</h1><p class="mut">${s}</p></div><div class="acts">${a}</div></div>`;
const qui = (p, plus = '') => `<div class="qui">${zellige(p)}<div><b>${esc(p.prenom)} ${esc(p.nom)}</b><br><span class="mut pt">${plus || p.id_patient}</span></div></div>`;
const table = (h, l, vide) => l.length ? `<table><thead><tr>${h.map(x => `<th scope="col">${x}</th>`).join('')}</tr></thead><tbody>${l.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>` : `<p class="mut">${vide}</p>`;
const bloc = (t, c) => `<section class="bloc"><h2>${t}</h2>${c}</section>`;

const ROLES = {
  admission: ['Admission', 'Patients, droits et rendez-vous', [['agenda', 'Agenda'], ['patients', 'Patients et droits'], ['accords', 'Accords préalables'], ['identites', 'Identités']]],
  medecin: ['Médecin', 'Consultations, ordonnances, vidéo', [['consultations', 'Consultations'], ['agenda', 'Mon agenda'], ['patients', 'Patients']]],
  labo: ['Laboratoire et imagerie', 'Analyses, images et comptes rendus', [['analyses', 'Analyses'], ['imagerie', 'Imagerie']]],
  facturation: ['Facturation', 'Feuilles de soins et envois', [['feuilles', 'Feuilles de soins'], ['messages', 'Messages HL7 et FHIR'], ['convertir', 'Convertisseur']]],
  patient: ['Patient', 'Droits, remboursements, accès', [['espace', 'Mon espace']]],
  direction: ['Direction', 'Préparation du transfert et contrôle', [['pilotage', 'Pilotage'], ['journal', 'Journal d’accès'], ['comptes', 'Comptes']]],
};
const SOUS = { dossier: ['medecin'], image: ['medecin', 'labo'], ordonnance: ['medecin', 'patient'], salle: ['medecin', 'patient'] }; // écrans hors menu
let E = null, vue = '', cible = '', choisi = null, cache = {}, recherche = '', arabe = false, tour = 0, attente = '';

async function api(methode, chemin, corps) {
  let r;
  try { r = await fetch('/api/' + chemin, { method: methode, headers: { 'Content-Type': 'application/json' }, body: corps ? JSON.stringify(corps) : undefined }) }
  catch { throw Error('Connexion interrompue. Vérifier Internet, puis réessayer.') }
  const o = await r.json().catch(() => ({ erreur: 'Le serveur ne répond pas. Réessayer dans un instant.' }));
  if (r.status == 401 && chemin != 'session' && E) { E = null; entree(); }
  if (!r.ok) throw Object.assign(Error(o.erreur), { code: r.status });
  return o;
}
function dire(t, ko) { const e = $('#toast'); e.textContent = t; e.className = ko ? 'ko' : ''; clearTimeout(dire.t); dire.t = setTimeout(() => e.textContent = '', ko ? 8000 : 4500) }

/* ---------- Page d'accueil ---------- */
const LOGOS = '<img src="um6ss.webp" alt="Université Mohammed VI des Sciences et de la Santé, Casablanca"><img src="esmise.webp" alt="École Supérieure Mohammed VI d’Ingénieurs en Sciences de la Santé">';
const MARQUE = '<span class="marque"><img src="logo.svg" width="52" height="52" alt=""><span class="noms2"><span>Jisr Sehha</span><span lang="ar">جسر الصحة</span></span></span>';
function mur() {
  let s = '';
  for (let y = 0; y < 8; y++) for (let x = 0; x < 9; x++) {
    const d = (x * 90 + hacher(x + ',' + y) % 260) + 'ms';
    s += `<g transform="translate(${x * 100} ${y * 100})">${dessin((g, i) => `class="${g == 'centre' ? 'ts' : g == 'coins' ? 't1' : 't' + (i % 2 ? 2 : 0)}" style="transition-delay:${d}"`)}</g>`;
  }
  return `<svg viewBox="0 0 900 800" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${s}</svg>`;
}
function accueil() {
  document.title = 'Jisr Sehha, la passerelle entre l’hôpital et l’assurance maladie';
  app.innerHTML = `<header class="haut">${MARQUE}<div class="acts">${btn('rejoindre', 'J’ai un code')}</div></header>
<div class="heros"><div><h1>Chaque feuille de soins, au bon guichet.</h1><p>Le 1er février 2027, la gestion de l’AMO du secteur public passe de la CNOPS à la CNSS. Jisr Sehha relie le système de l’hôpital au bon organisme, à la bonne date.</p>
<div class="acts">${btn('ouvrir', 'Ouvrir mon hôpital d’essai', '', 'p')}</div><p class="pt">Gratuit, sans inscription. Votre espace est privé et rempli de patients fictifs.</p></div>
<div class="mur" id="mur">${mur()}<div class="date"><div><strong id="mj">31 janvier 2027</strong><p id="mo">Le secteur public envoie à la CNOPS.</p></div>${btn('basculer', 'Passer au 1er février')}</div></div></div>
<section class="trois"><div><h2>Le bon organisme</h2><p>Jisr Sehha lit le régime du patient et la date d’envoi. Une feuille partie à la mauvaise caisse revient rejetée ; ici, elle part juste.</p></div><div><h2>La bonne personne</h2><p>Chaque identité dessine son zellige. Deux fiches qui se ressemblent montrent leurs différences au premier regard.</p></div><div><h2>Rien de trop</h2><p>Six profils, chacun limité à son travail. Le diagnostic reste à l’hôpital, et chaque accès laisse une trace.</p></div><div><h2>L’image et son compte rendu</h2><p>Radio, scanner et IRM arrivent au format DICOM. Le médecin ouvre l’image, la règle et la mesure dans la page.</p></div><div><h2>Une ordonnance plus sûre</h2><p>Un médicament contraire à une allergie connue est bloqué avant la signature. L’ordonnance est prête à imprimer.</p></div><div><h2>Du premier appel à l’accord</h2><p>La téléconsultation se fait en vidéo, et l’accord de la caisse se demande avant l’hospitalisation.</p></div></section>
<footer class="pied"><div class="acts" style="gap:32px">${LOGOS}</div><p class="pt mut">Projet étudiant de SENHAJI Anas et Abdalalim BAYAD, filière Génie Digital en Santé. Prototype pédagogique sans lien avec la CNOPS ni la CNSS : leurs réponses sont simulées. Ne saisir aucune donnée réelle.</p></footer>`;
}
function basculer() {
  const m = $('#mur'), a = m.classList.toggle('apres');
  $('#mj').textContent = a ? '1er février 2027' : '31 janvier 2027'; $('#mo').textContent = `Le secteur public envoie à la ${a ? 'CNSS' : 'CNOPS'}.`;
  m.querySelector('button').textContent = a ? 'Revenir au 31 janvier' : 'Passer au 1er février';
}

/* ---------- Connexion ---------- */
function entree(code = localStorage.jisr || '') {
  document.title = 'Entrer dans Jisr Sehha';
  app.innerHTML = `<header class="haut">${MARQUE}<div class="acts">${btn('quitter', 'Changer d’espace')}</div></header><div class="entree"><h1>Qui entre dans l’hôpital ?</h1>
<p>Choisir un profil de démonstration. ${code ? `Code de l’espace : <b>${esc(code)}</b>, à donner à ses coéquipiers pour travailler ensemble.` : ''}</p>
<div class="roles">${Object.entries(ROLES).map(([r, [t, s]]) => `<button type="button" data-a="entrer" data-d="${r}">${zellige({ nom: t + s, prenom: r, date_naissance: r, cin: r }, 56)}<span><b>${t}</b><span class="mut pt">${s}</span></span></button>`).join('')}</div>
<details><summary>Entrer avec un compte personnel</summary><form id="connexion" style="max-width:420px;margin-top:16px"><label>Identifiant<input name="identifiant" autocomplete="username" required></label><label>Mot de passe<input name="mot_de_passe" type="password" autocomplete="current-password" required></label><button class="p">Se connecter</button><p class="mut pt">La direction crée les comptes. Les six profils ci-dessus utilisent le mot de passe pont-2027.</p></form></details></div>`;
}
async function connecter(identifiant, mot_de_passe) {
  E = await api('POST', 'session', { identifiant, mot_de_passe });
  cache = {}; choisi = null; arabe = false; aller(ROLES[E.moi.role][2][0][0]);
}

/* ---------- Coque ---------- */
const aller = (v, c = '') => { const h = '#' + v + (c ? '/' + c : ''); if (location.hash == h) dessiner(); else location.hash = h };
function calendrier() {
  let h = '';
  for (let i = 0; i < 14; i++) {
    const d = new Date(2027, 0, 25 + i, 12), iso = `2027-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    h += `<button type="button" data-a="date" data-d="${iso}" class="${iso >= E.transfert ? 'a' : ''}${iso == E.transfert ? ' b' : ''}" aria-pressed="${iso == E.date}" aria-label="${jour(iso)}"><small>${d.toLocaleDateString('fr-FR', { weekday: 'short' }).replace('.', '')}</small>${d.getDate()}</button>`;
  }
  const n = E.jours;
  return `<div class="jours"><p><b>${jour(E.date)}</b>${n > 0 ? `Transfert dans ${n} jour${n > 1 ? 's' : ''}` : 'Régime public géré par la CNSS'}</p><div class="cases" role="group" aria-label="Date simulée">${h}</div></div>`;
}
async function dessiner(garder) {
  if (!E) return;
  clinique.quitter();
  const n = ++tour, [v, c] = location.hash.slice(1).split('/'), menu = ROLES[E.moi.role][2];
  vue = VUES[v] && (menu.some(m => m[0] == v) || SOUS[v]?.includes(E.moi.role)) ? v : menu[0][0]; cible = c || '';
  if (!$('.coque') || !garder) {
    app.innerHTML = `<div class="coque"><aside class="rail">${MARQUE}<nav aria-label="Menu">${menu.map(m => `<a href="#${m[0]}" ${m[0] == vue || SOUS[vue] && m[0] == { medecin: 'consultations', labo: 'imagerie', patient: 'espace' }[E.moi.role] ? 'aria-current="page"' : ''}>${m[1]}</a>`).join('')}</nav><div class="moi"><div class="nom"><b>${esc(E.moi.nom)}</b><br>${ROLES[E.moi.role][0]}</div><div class="nom">Espace <code>${esc(E.espace)}</code></div>${btn('sortir', 'Changer de profil')}</div></aside><div><div id="cal">${calendrier()}</div><main id="vue" tabindex="-1"><p class="mut">Chargement…</p></main></div></div>`;
    if (!garder) scrollTo(0, 0);
  } else $('#cal').innerHTML = calendrier();
  $('.cases [aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
  try { const h = await VUES[vue](); if (n == tour) $('#vue').innerHTML = h } catch (e) { if (n == tour && $('#vue')) $('#vue').innerHTML = `<div class="box ko">${esc(e.message)}</div>` }
  document.title = (ROLES[E?.moi.role]?.[2].find(m => m[0] == vue)?.[1] || 'Dossier') + ' · Jisr Sehha';
}

/* ---------- Écrans ---------- */
const mesure = a => a.statut == 'Validée' ? `<b>${nb(a.valeur)} ${esc(a.unite)}</b> ${a.valeur < a.mini ? tag('bas', 'y') : a.valeur > a.maxi ? tag('élevé', 'y') : tag('normal', 'ok')}` : tag('En attente', 'y');
function feuille(f) {
  const p = { nom: f.nom, prenom: f.prenom, date_naissance: f.date_naissance, cin: f.cin };
  return `<article class="papier ${f.gestionnaire || ''}"><header><div><h2>Feuille de soins</h2><p class="mut pt">${f.id_feuille}, soins du ${court(f.date_soin)}</p></div>${zellige(p, 58)}</header>
<dl><dt>Patient</dt><dd>${esc(f.patient)}</dd><dt>Régime</dt><dd>${esc(f.regime)}</dd><dt>Organisme</dt><dd>${org(f.gestionnaire)}</dd></dl>
<table><tbody>${f.actes.map(a => `<tr><td>${esc(a.libelle)}${a.quantite > 1 ? ' × ' + a.quantite : ''}</td><td>${dh(a.montant)}</td></tr>`).join('')}</tbody></table>
<div class="somme"><span>Part AMO${f.taux ? `, ${Math.round(f.taux * 100)} %` : ''}</span><b>${f.taux ? dh(f.amo) : 'Non calculée'}</b></div>${f.taux ? `<p class="mut pt">Reste ${dh(f.reste)} pour le patient ou sa mutuelle${f.mutuelle ? ' (' + esc(f.mutuelle) + ')' : ''}</p>` : ''}
${f.statut == 'À envoyer' ? '' : `<div class="cachet ${f.statut == 'Rejetée' ? 'ko' : ''}">${f.statut}<small>${esc(f.destinataire)}, réponse simulée</small></div>`}</article>`;
}
const VUES = {
  async feuilles() {
    const l = cache.feuilles = await api('GET', 'feuilles'), rang = f => ['Rejetée', 'À envoyer', 'Acceptée'].indexOf(f.statut) * 2 + (f.regime == 'AMO secteur privé');
    l.sort((a, b) => rang(a) - rang(b));
    const f = l.find(x => x.id_feuille == choisi) || l[0], pretes = l.filter(x => x.statut != 'Acceptée' && x.controles.every(c => c.ok));
    if (!f) return tete('Feuilles de soins', 'Aucune feuille pour le moment.');
    const bloque = f.controles.some(c => !c.ok);
    return tete('Feuilles de soins', 'Changer la date en haut de l’écran : l’organisme suit, le montant reste.', (pretes.length ? btn('toutes', `Envoyer les ${pretes.length} feuilles prêtes`, '', 'p') : '') + btn('csv', 'Exporter en CSV'))
      + `<div class="atelier"><div class="pile" role="group" aria-label="Liste des feuilles">${l.map(x => `<button type="button" data-a="choisir" data-d="${x.id_feuille}" ${x == f ? 'aria-current="true"' : ''}>${zellige(x, 40)}<span><b>${esc(x.patient)}</b><br>${statut(x.statut)}</span></button>`).join('')}</div>
<div class="poste">${feuille(f)}<div>${f.statut == 'Rejetée' ? `<div class="box ko" style="margin-bottom:16px"><b>Rejet de la ${esc(f.destinataire)}</b><br>${esc(f.motif_rejet)}</div>` : ''}
${f.statut == 'Acceptée' ? `<div class="box ok"><b>Réglée par la ${esc(f.destinataire)}</b><br>Réponse reçue le ${jour(f.date_envoi)}.</div>` : `<h2>Sept contrôles avant l’envoi</h2><ul class="ctrl">${f.controles.map(c => `<li class="${c.ok ? '' : 'ko'}"><span>${c.ok ? '✓' : '✕'}</span><div><b>${c.nom}</b><br><span class="mut pt">${esc(c.detail)}</span></div></li>`).join('')}</ul>`}
<div class="acts" style="margin-top:18px">${f.statut == 'Acceptée' ? '' : `<button type="button" class="p" data-a="emettre" data-d="${f.id_feuille}" ${bloque ? 'disabled' : ''}>${f.statut == 'Rejetée' ? 'Corriger et renvoyer' : 'Envoyer avec Jisr Sehha'}</button>`}${f.statut == 'À envoyer' && f.regime != 'AMO secteur privé' ? btn('brut', 'Envoyer sans Jisr Sehha', f.id_feuille) : ''}${btn('imprimer', 'Imprimer')}</div></div></div></div>`;
  },
  async messages() {
    const l = cache.messages = await api('GET', 'messages'), m = l.find(x => x.id_message == cible) || l[0];
    return tete('Messages HL7 et FHIR', 'HL7 v2 circule dans l’hôpital, FHIR R4 sort vers les organismes. Le diagnostic n’y figure jamais.', m ? btn('telecharger', 'Télécharger ce message', m.id_message) : '')
      + (m ? `<div class="atelier"><div class="pile">${l.map(x => `<button type="button" data-a="message" data-d="${x.id_message}" ${x == m ? 'aria-current="true"' : ''}><span><b>${esc(x.type)}</b> ${tag(x.standard)}<br><span class="mut pt">${esc(x.emetteur)} vers ${esc(x.destinataire)}, ${court(x.date)}</span></span></button>`).join('')}</div><pre tabindex="0">${esc(m.contenu)}</pre></div>` : '<p>Aucun message.</p>');
  },
  async convertir() {
    return tete('Convertisseur', 'Le segment PID d’un message HL7 v2 devient une ressource FHIR Patient, et inversement.')
      + `<form id="convertir"><div class="deux"><label>Texte à convertir<textarea name="texte" rows="14" spellcheck="false" style="font:14px/1.55 ui-monospace,Consolas,monospace">MSH|^~\\&amp;|HOPITAL|CASA|JISR|CASA|202701290900||ADT^A01|MSG1|P|2.5\nPID|1||IPP-1001^^^CH_JISR||BENNANI^Salma||19720418|F</textarea></label><div><p style="font-weight:500;margin-bottom:5px">Résultat</p><pre id="res" style="min-height:290px">Le résultat s’affiche ici.</pre></div></div><div class="acts"><button class="p" name="sens" value="hl7">HL7 vers FHIR</button><button name="sens" value="fhir">FHIR vers HL7</button></div></form>`;
  },
  async patients() {
    const l = cache.patients = await api('GET', 'patients?q=' + encodeURIComponent(recherche)), adm = E.moi.role == 'admission';
    return tete('Patients et droits', adm ? 'Identité et couverture, sans aucune donnée médicale.' : 'Choisir un patient pour ouvrir son dossier.', adm ? btn('nouveau', 'Nouveau patient', '', 'p') : '')
      + `<form id="chercher" class="acts" style="display:flex;margin-bottom:12px"><input name="q" type="search" aria-label="Nom, CIN ou numéro de dossier" placeholder="Nom, CIN ou numéro de dossier" value="${esc(recherche)}" style="max-width:380px"><button>Rechercher</button></form>`
      + table(['Patient', 'Régime', 'Organisme', 'Droits', ''], l.map(p => [qui(p, `${p.id_patient}, ${p.age} ans`), `${esc(p.regime)}<br><span class="mut pt">${esc(p.affiliation.qualite)}, ${esc(p.affiliation.matricule)}</span>`, org(p.gestionnaire), `${tag(p.droits ? 'Ouverts' : 'Fermés', p.droits ? 'ok' : 'ko')}<br><span class="mut pt">${esc(p.droits_detail)}</span>`,
        adm ? `<div class="acts">${btn('admettre', 'Admettre', p.id_patient)}${p.affiliation.regime == 'ETUDIANT' ? btn('rattacher', 'Rattacher à un parent', p.id_patient) : ''}</div>` : btn('dossier', 'Ouvrir le dossier', p.id_patient)]), 'Aucun patient trouvé.');
  },
  async identites() {
    const l = await api('GET', 'identites');
    return tete('Rapprochement d’identités', 'Le motif de droite compare la fiche CNSS à celle de l’hôpital : une pièce vide est une différence.')
      + `<p class="box">Centre du motif : la CIN. Coins : la date de naissance. Pétales : le nom. Le score propose, l’agent décide.</p><div style="margin-top:24px">` + l.map(i => { const f = (p, a) => `<div class="qui">${zellige(p, 84, a)}<div><b>${esc(p.prenom)} ${esc(p.nom)}</b><br><span class="mut pt">né(e) le ${court(p.date_naissance)}<br>CIN ${esc(p.cin || 'absente')}</span></div></div>`;
        return `<div class="duo">${f(i.sih)}<div class="score"><b>${i.score}</b><span class="mut pt">sur 100</span></div>${f(i.cnss, i.sih)}<div>${tag(i.avis, i.score >= 90 ? 'ok' : i.score >= 45 ? 'y' : 'ko')}<div class="acts" style="margin-top:10px">${i.decision ? `<span>Décision : <b>${i.decision == 'Rapproché' ? 'même personne' : 'personnes distinctes'}</b></span>` : btn('identite', 'Même personne', i.id + '|Rapproché') + btn('identite', 'Distinctes', i.id + '|Distinct')}</div></div></div>` }).join('') + '</div>';
  },
  async agenda() {
    const l = await api('GET', 'rendezvous'), adm = E.moi.role == 'admission', jours = [...new Set(l.map(r => r.debut.slice(0, 10)))].filter(d => d >= E.date);
    return tete(adm ? 'Agenda' : 'Mon agenda', 'Créneaux de 30 minutes, du lundi au vendredi.', adm ? btn('rdv', 'Nouveau rendez-vous', '', 'p') : '')
      + (jours.length ? jours.map(d => bloc(d == E.date ? `Aujourd’hui, ${jour(d)}` : jour(d), table(['Heure', 'Patient', 'Médecin', 'Motif', ''], l.filter(r => r.debut.startsWith(d)).map(r => [`<b>${r.debut.slice(11)}</b>`, qui({ ...r, date_naissance: r.date_naissance || '' }), `${esc(r.medecin)}<br><span class="mut pt">${esc(r.specialite)}</span>`, esc(r.motif) + (r.video ? '<br>' + tag('Vidéo') : ''), r.statut != 'Prévu' || !adm ? (r.video && !adm && r.statut == 'Prévu' && d == E.date ? btn('salle', 'Ouvrir la salle vidéo', r.id_rdv, 'p') : statut(r.statut)) : `<div class="acts">${d == E.date && !r.video ? btn('accueillir', 'Le patient est là', r.id_rdv, 'p') : ''}${btn('annuler', 'Annuler', r.id_rdv)}</div>`]), ''))).join('') : '<p>Aucun rendez-vous à venir.</p>');
  },
  async consultations() {
    const l = await api('GET', 'consultations');
    return tete('Consultations', 'Les comptes rendus à écrire viennent en premier.') + table(['Patient', 'Date', 'Motif', 'Médecin', ''], l.sort((a, b) => !!a.observation - !!b.observation).map(c => [qui(c), court(c.date_soin), esc(c.motif) + (c.type == 'HOSPITALISATION' ? ' ' + tag('Hospitalisation') : ''), esc(c.medecin), `<div class="acts">${c.observation ? tag('Compte rendu fait', 'ok') : tag('À rédiger', 'y')}${btn('dossier', 'Ouvrir', c.id_patient)}</div>`]), 'Aucune consultation.');
  },
  async dossier() {
    const p = cache.dossier = await api('GET', 'dossiers/' + encodeURIComponent(cible));
    return `<div class="tete"><div class="qui" style="gap:20px">${zellige(p, 92)}<div><h1>${esc(p.prenom)} ${esc(p.nom)}</h1><p class="mut">${p.id_patient}, ${p.age} ans, ${esc(p.regime)}</p></div></div></div>
<div class="deux"><div class="box ${p.allergies ? 'ko' : ''}"><b>Allergies :</b> ${esc(p.allergies || 'aucune connue')}</div><div class="box"><b>Antécédents :</b> ${esc(p.antecedents || 'aucun connu')}</div></div><p style="margin-top:8px">${btn('allergies', 'Modifier les allergies et antécédents', '', 'lien')}</p>`
      + p.consultations.map(c => bloc(esc(c.motif), `<p class="mut">${jour(c.date_soin)}, ${esc(c.medecin)}</p><p>${esc(c.observation || 'Compte rendu à rédiger.')}</p>${c.diagnostic ? `<p><b>Diagnostic :</b> ${esc(c.diagnostic)}</p>` : ''}${c.prescription ? `<p><b>Conduite à tenir :</b> ${esc(c.prescription)}</p>` : ''}${c.analyses.map(a => `<p>${esc(a.libelle)} : ${mesure(a)}</p>`).join('')}${clinique.dansConsultation(p, c)}<div class="acts" style="margin-top:12px">${btn('rediger', c.observation ? 'Modifier le compte rendu' : 'Rédiger le compte rendu', c.id_consultation)}${btn('analyser', 'Demander une analyse', c.id_consultation)}${clinique.boutons(c)}</div>`)).join('');
  },
  async analyses() {
    const l = await api('GET', 'analyses');
    return tete('Analyses', 'Valider un résultat l’envoie au médecin et l’ajoute à la feuille de soins.') + table(['Patient', 'Analyse', 'Valeurs normales', 'Résultat'], l.map(a => [qui(a), esc(a.libelle), `${nb(a.mini)} à ${nb(a.maxi)} ${esc(a.unite)}`, a.statut == 'Validée' ? mesure(a) : `<form class="acts" data-f="resultat" data-d="${a.id_analyse}" style="display:flex"><input name="valeur" inputmode="decimal" required aria-label="Résultat en ${esc(a.unite)}" placeholder="${esc(a.unite)}" style="width:110px"><button class="p">Valider</button></form>`]), 'Aucune analyse demandée.');
  },
  async pilotage() {
    const p = await api('GET', 'pilotage'), max = Math.max(1, ...p.organismes.map(o => o.montant)), t = p.preparation.taches;
    return tete('Pilotage du transfert', `${p.preparation.changent_de_gestionnaire} patients sur ${p.preparation.patients} changent d’organisme le 1er février 2027.`)
      + `<div class="chiffres"><div><b>${Math.max(0, E.jours)}</b>jour${E.jours > 1 ? 's' : ''} avant le transfert</div><div><b>${p.attente}</b>feuilles à envoyer</div><div><b>${p.bloquees}</b>retenues par un contrôle</div><div><b>${t.length}</b>points à régler</div></div>`
      + bloc('À régler avant le transfert', table(['Point', 'Patient', 'Explication'], t.map(x => [tag(x.type, x.type == 'Droits à rétablir' ? 'ko' : 'y'), `<b>${esc(x.patient)}</b><br><span class="mut pt">${x.id_patient}</span>`, esc(x.detail)]), 'Tout est réglé.'))
      + `<div class="deux">${bloc('Montants réglés', p.organismes.map(o => `<div class="barre"><span>${o.nom}</span><i class="${o.nom}" style="width:${o.montant / max * 100}%"></i><span>${dh(o.montant)}</span></div>`).join(''))}${bloc('Pourquoi des feuilles sont retenues', Object.entries(p.motifs).map(([k, v]) => `<div class="barre" style="grid-template-columns:200px 1fr 30px"><span>${k}</span><i style="width:${v / Math.max(...Object.values(p.motifs)) * 100}%"></i><span>${v}</span></div>`).join('') || '<p class="mut">Aucune feuille retenue.</p>')}</div>`;
  },
  async journal() {
    const j = await api('GET', 'journal');
    return tete('Journal d’accès', 'Chaque ligne porte l’empreinte de la précédente. Une retouche casse la chaîne.') + (j.alteree ? `<div class="box ko"><b>Chaîne rompue à la ligne ${j.alteree}.</b></div>` : '<div class="box ok"><b>Chaîne vérifiée.</b> Aucune ligne n’a été modifiée.</div>')
      + `<div style="margin-top:20px">${table(['Heure (UTC)', 'Qui', 'Action', 'Dossier', 'Empreinte'], j.lignes.map(l => [esc(l.horodatage.slice(0, 16)), esc(l.role), esc(l.action), esc(l.objet), `<code class="pt">${l.empreinte.slice(0, 10)}</code>`]), 'Journal vide.')}</div>`;
  },
  async comptes() {
    const l = await api('GET', 'comptes');
    return tete('Comptes', 'Chaque personne entre avec son propre compte et son seul profil.', btn('compte', 'Nouveau compte', '', 'p')) + table(['Nom', 'Identifiant', 'Profil', 'État', ''], l.map(u => [`<b>${esc(u.nom)}</b>`, esc(u.identifiant), ROLES[u.role][0], tag(u.actif ? 'Actif' : 'Fermé', u.actif ? 'ok' : 'ko'), u.identifiant == E.moi.identifiant ? '' : btn('etatcompte', u.actif ? 'Fermer' : 'Rouvrir', u.identifiant + '/' + (u.actif ? 'fermer' : 'ouvrir'))]), '')
      + bloc('Données de l’espace', `<p>Revenir aux patients fictifs de départ. Les comptes sont conservés.</p><div class="acts" style="margin-top:10px">${btn('reset', 'Réinitialiser les données')}</div>`);
  },
  async espace() {
    const p = cache.espace = await api('GET', 'mon-espace'), ar = arabe, t = (f, a) => ar ? a : f;
    const st = { 'À envoyer': 'في انتظار الإرسال', 'Acceptée': 'مقبولة', 'Rejetée': 'مرفوضة', 'Prévu': 'محدد', 'Venu': 'تم', 'Annulé': 'ملغى' }, s = x => tag(t(x, st[x]), { 'Acceptée': 'ok', 'Rejetée': 'ko', 'Venu': 'ok' }[x] || 'y');
    const an = { TSH: 'هرمون الغدة الدرقية (TSH)', GLY: 'سكر الدم', HBA1C: 'السكر التراكمي', CREA: 'الكرياتينين' }, d = x => t(jour(x), new Date(x.slice(0, 10) + 'T12:00').toLocaleDateString('ar-MA', { day: 'numeric', month: 'long', year: 'numeric' }));
    return `<div ${ar ? 'lang="ar" dir="rtl"' : ''}><div class="tete"><div class="qui" style="gap:20px">${zellige(p, 92)}<div><h1>${t('Bonjour', 'مرحبا')} ${esc(ar && p.prenom == 'Salma' ? 'سلمى' : p.prenom)}</h1><p class="mut">${t('Voici votre zellige : il est dessiné à partir de votre identité.', 'هذا زليجك الخاص، مرسوم انطلاقا من هويتك.')}</p></div></div>${btn('langue', t('العربية', 'Français'))}</div>
<div class="box ${p.gestionnaire == 'CNSS' ? 'ok' : ''}"><b>${t('Votre assurance est gérée par la', 'تأمينكم يدبره')} ${esc(p.gestionnaire || '')}.</b> ${p.affiliation.regime == 'PUBLIC' ? E.jours > 0 ? t('Le 1er février 2027, la CNSS prend le relais. Vous n’avez rien à faire et votre taux ne change pas.', 'ابتداء من فاتح فبراير 2027 يتولى CNSS التدبير. لا يلزمكم أي إجراء ونسبة التغطية لا تتغير.') : t('Votre taux n’a pas changé.', 'نسبة التغطية لم تتغير.') : ''}</div>
${bloc(t('Mes rendez-vous', 'مواعيدي'), table([t('Date', 'التاريخ'), t('Médecin', 'الطبيب'), ''], p.rendezvous.filter(r => r.debut.slice(0, 10) >= E.date).map(r => [`<b>${d(r.debut)}, ${r.debut.slice(11)}</b>`, esc(r.medecin) + (r.video ? ' ' + tag(t('Vidéo', 'فيديو')) : ''), `<div class="acts">${r.video && r.statut == 'Prévu' && r.debut.startsWith(E.date) ? btn('salle', t('Rejoindre la vidéo', 'الانضمام إلى الفيديو'), r.id_rdv, 'p') : ''}${s(r.statut)}${r.statut == 'Prévu' ? btn('monannul', t('Annuler', 'إلغاء'), r.id_rdv) : ''}</div>`]), t('Aucun rendez-vous à venir.', 'لا توجد مواعيد قادمة.')) + `<div class="acts" style="margin-top:14px">${btn('monrdv', t('Prendre rendez-vous', 'حجز موعد'), '', 'p')}</div>`)}
${bloc(t('Mes feuilles de soins', 'أوراق العلاج'), table([t('Soins', 'العلاج'), t('Organisme', 'الهيئة'), t('Suivi', 'الحالة'), t('Pris en charge', 'مبلغ التغطية')], p.feuilles.map(f => [d(f.date_soin), org(f.gestionnaire), s(f.statut), `<b>${ar ? dh(f.amo).replace('DH', 'درهم') : dh(f.amo)}</b>`]), t('Aucune feuille.', 'لا توجد أوراق.')))}
${clinique.dansEspace(p)}
${bloc(t('Mes analyses', 'تحاليلي'), p.consultations.flatMap(c => c.analyses).map(a => `<p>${esc(t(a.libelle, an[a.code]))} : ${a.statut == 'Validée' ? `<b dir="ltr">${nb(a.valeur)} ${esc(a.unite)}</b>` : tag(t('En attente', 'في الانتظار'), 'y')}</p>`).join('') || `<p class="mut">${t('Aucune analyse.', 'لا توجد تحاليل.')}</p>`)}
${bloc(t('Qui a consulté mon dossier', 'من اطلع على ملفي'), p.acces.slice(0, 8).map(a => `<p>${esc(a.role)} : ${esc(a.action.toLowerCase())} <span class="mut pt">${esc(a.horodatage.slice(0, 16))} UTC</span></p>`).join('') || `<p class="mut">${t('Personne pour le moment.', 'لا أحد حتى الآن.')}</p>`)}</div>`;
  },
};

/* ---------- Fenêtres ---------- */
function fenetre(titre, corps, valider, action) {
  dlg.innerHTML = `<h2 id="dt">${titre}</h2><form>${corps}<p class="box ko" id="err" hidden></p><div class="acts"><button class="p">${valider}</button>${btn('fermer', 'Annuler')}</div></form>`;
  dlg.querySelector('form').onsubmit = async e => {
    e.preventDefault(); const b = e.submitter; if (b) b.disabled = true;
    try { const m = await action(Object.fromEntries(new FormData(e.target))); dlg.close(); if (m) dire(m); dessiner(1) }
    catch (x) { const p = $('#err'); if (p) { p.hidden = false; p.textContent = x.message } } finally { if (b) b.disabled = false }
  };
  if (!dlg.open) dlg.showModal();
}
const options = (l, v = '') => l.map(([a, t]) => `<option value="${esc(a)}" ${a == v ? 'selected' : ''}>${esc(t)}</option>`).join('');
const medecins = () => options(E.medecins.map(m => [m.inpe, `${m.nom}, ${m.specialite}`]));
function choisirCreneau(titre, avant, envoyer) {
  let d = new Date(E.date + 'T12:00'); while ([0, 6].includes(d.getDay())) d.setDate(d.getDate() + 1);
  const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  fenetre(titre, `${avant}<div class="g2"><label>Médecin<select name="inpe">${medecins()}</select></label><label>Jour<input type="date" name="jour" value="${iso}" min="${E.date}" max="2027-03-31" required></label></div><div><p style="font-weight:500;margin-bottom:6px">Heure</p><div class="creneaux" id="cr"></div></div><div class="g2"><label>Motif<input name="motif" maxlength="200" required></label><label>Lieu<select name="mode">${options([['cabinet', 'À l’hôpital'], ['video', 'En vidéo']])}</select></label></div>`, 'Réserver', v => { if (!v.heure) throw Error('Choisir une heure.'); return envoyer({ ...v, debut: `${v.jour}T${v.heure}` }) });
  const f = dlg.querySelector('form'), maj = async () => { const l = await api('GET', `creneaux?inpe=${f.inpe.value}&jour=${f.jour.value}`).catch(() => []); $('#cr').innerHTML = l.map(h => `<label><input type="radio" name="heure" value="${h}"><span>${h}</span></label>`).join('') || '<p class="mut">Aucun créneau ce jour-là. Choisir un autre jour.</p>' };
  f.inpe.onchange = f.jour.onchange = maj; maj();
}
function sauver(nom, type, texte) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([texte], { type })); a.download = nom; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) }

/* ---------- Actions ---------- */
const ACTIONS = {
  basculer, fermer() { dlg.close() }, imprimer() { print() },
  async ouvrir() { const r = await api('POST', 'espaces', {}); localStorage.jisr = r.code; entree(r.code) },
  rejoindre() { fenetre('Rejoindre un espace', '<label>Code de l’espace<input name="code" required autocomplete="off" style="text-transform:uppercase"></label>', 'Rejoindre', async v => { const r = await api('POST', 'espaces', v); localStorage.jisr = r.code; entree(r.code) }) },
  entrer: r => connecter(r, 'pont-2027'),
  quitter() { delete localStorage.jisr; history.replaceState(null, '', '/'); accueil() },
  async sortir() { await api('DELETE', 'session'); E = null; dire(''); history.replaceState(null, '', '/'); entree() },
  async date(d) { const av = E.gestionnaire_public; E = await api('POST', 'date', { date: d }); if (av != E.gestionnaire_public) dire(`Le régime public est maintenant géré par la ${E.gestionnaire_public}.`); await dessiner(1); $('.cases [aria-pressed=true]')?.focus({ preventScroll: true }) },
  choisir(d) { choisi = d; dessiner(1) }, message(d) { aller('messages', d) }, dossier(d) { aller('dossier', d) },
  async emettre(d) { choisi = d; const f = await api('POST', `feuilles/${d}/emettre`); dire(`La ${f.destinataire} accepte la feuille : ${dh(f.montant_amo)}.`) ; dessiner(1) },
  async brut(d) { choisi = d; const f = await api('POST', `feuilles/${d}/emettre`, { sans_passerelle: true }); dire(f.statut == 'Rejetée' ? `Rejet de la ${f.destinataire}.` : `La ${f.destinataire} accepte la feuille.`, f.statut == 'Rejetée'); dessiner(1) },
  async toutes() { const r = await api('POST', 'feuilles/toutes/emettre'); dire(`${r.envoyees} feuille${r.envoyees > 1 ? 's' : ''} envoyée${r.envoyees > 1 ? 's' : ''}, ${dh(r.montant)} acceptés.`); dessiner(1) },
  csv() { const c = v => { v = String(v ?? ''); if (/^[=+\-@]/.test(v)) v = "'" + v; return `"${v.replace(/"/g, '""')}"` }; sauver('feuilles.csv', 'text/csv', '\ufeff' + [['Feuille', 'Patient', 'Date des soins', 'Régime', 'Organisme', 'Statut', 'Total', 'Part AMO'], ...cache.feuilles.map(f => [f.id_feuille, f.patient, f.date_soin, f.regime, f.gestionnaire, f.statut, nb(f.total), nb(f.amo)])].map(l => l.map(c).join(';')).join('\r\n')) },
  telecharger(d) { const m = cache.messages.find(x => x.id_message == d), j = m.standard != 'HL7 v2'; sauver(`${m.type.replace(/\W/g, '_')}_${m.id_message}.${j ? 'json' : 'hl7'}`, 'text/plain', m.contenu) },
  async identite(d) { const [i, decision] = d.split('|'); await api('POST', 'identites/' + i, { decision }); dire('Décision enregistrée dans le journal.'); dessiner(1) },
  async accueillir(d) { await api('POST', `rendezvous/${d}/accueillir`); dire('Patient accueilli. La consultation et la feuille de soins sont ouvertes.'); dessiner(1) },
  async annuler(d) { await api('POST', `rendezvous/${d}/annuler`); dire('Rendez-vous annulé.'); dessiner(1) },
  async monannul(d) { await api('POST', `mes-rendezvous/${d}/annuler`); dire(arabe ? 'تم إلغاء الموعد.' : 'Rendez-vous annulé.'); dessiner(1) },
  langue() { arabe = !arabe; dessiner(1) },
  async etatcompte(d) { await api('POST', 'comptes/' + d); dire('Compte mis à jour.'); dessiner(1) },
  reset() { fenetre('Réinitialiser les données ?', '<p>Tout ce qui a été saisi dans cet espace sera effacé, sauf les comptes.</p>', 'Réinitialiser', async () => { E = await api('POST', 'reinitialiser'); choisi = null; return 'Données de départ rétablies.' }) },
  async rdv() { const l = await api('GET', 'patients'); choisirCreneau('Nouveau rendez-vous', `<label>Patient<select name="id_patient">${options(l.map(p => [p.id_patient, `${p.nom} ${p.prenom}, ${p.id_patient}`]))}</select></label>`, async v => { await api('POST', 'rendezvous', v); return 'Rendez-vous enregistré.' }) },
  monrdv() { choisirCreneau('Prendre rendez-vous', '', async v => { await api('POST', 'mes-rendezvous', v); return 'Rendez-vous enregistré.' }) },
  admettre(d) { const p = cache.patients.find(x => x.id_patient == d); fenetre(`Admettre ${esc(p.prenom)} ${esc(p.nom)}`, `${p.droits ? '' : `<p class="box ko">${esc(p.droits_detail)}</p>`}<div class="g2"><label>Venue<select name="type">${options([['AMBULATOIRE', 'Consultation'], ['HOSPITALISATION', 'Hospitalisation']])}</select></label><label>Jours d’hospitalisation<input type="number" name="jours" min="1" max="60" value="1"></label></div><label>Médecin<select name="inpe">${medecins()}</select></label><label>Motif<input name="motif" required maxlength="200"></label>`, 'Enregistrer l’admission', async v => { await api('POST', 'consultations', { ...v, id_patient: d }); return 'Admission enregistrée. La feuille de soins est ouverte.' }) },
  rattacher(d) { fenetre('Rattacher au régime d’un parent', '<label>Matricule du parent assuré<input name="matricule" required placeholder="PUB-700102"></label><p class="mut pt">Pour l’essai : PUB-700102 ou PRV-900103.</p>', 'Rattacher', async v => { await api('POST', `patients/${d}/rattacher`, v); return 'Rattachement enregistré.' }) },
  nouveau() { fenetre('Nouveau patient', `<p class="box">Saisir uniquement des données inventées.</p><div class="g2"><label>Nom<input name="nom" required maxlength="80"></label><label>Prénom<input name="prenom" required maxlength="80"></label><label>Date de naissance<input type="date" name="date_naissance" required max="${E.date}"></label><label>Sexe<select name="sexe">${options([['F', 'Féminin'], ['M', 'Masculin']])}</select></label><label>CIN (facultatif)<input name="cin" maxlength="12"></label><label>Ville<input name="ville" maxlength="60"></label><label>Régime<select name="regime">${options([['PUBLIC', 'AMO secteur public'], ['PRIVE', 'AMO secteur privé'], ['ETUDIANT', 'AMO étudiants']])}</select></label><label>Matricule<input name="matricule" required maxlength="30"></label><label>Qualité<select name="qualite">${options(['assuré', 'conjoint', 'enfant', 'étudiant'].map(x => [x, x]))}</select></label><label style="align-content:end"><span class="acts"><input type="checkbox" name="certificat" value="1"> Certificat de scolarité</span></label></div>`, 'Créer le dossier', async v => { const p = await api('POST', 'patients', v); return `Dossier ${p.id_patient} créé.` }) },
  rediger(d) { const c = cache.dossier.consultations.find(x => x.id_consultation == d); fenetre('Compte rendu', `<label>Observation<textarea name="observation" required>${esc(c.observation)}</textarea></label><label>Diagnostic<input name="diagnostic" value="${esc(c.diagnostic)}"></label><label>Conduite à tenir<textarea name="prescription">${esc(c.prescription)}</textarea></label><p class="mut pt">Le diagnostic reste dans l’hôpital. Il n’est pas envoyé à l’assurance.</p>`, 'Enregistrer', async v => { await api('PUT', 'consultations/' + d, v); return 'Compte rendu enregistré.' }) },
  analyser(d) { fenetre('Demander une analyse', `<label>Analyse<select name="code">${options(E.analyses.map(a => [a.code, a.libelle]))}</select></label>`, 'Envoyer au laboratoire', async v => { await api('POST', 'analyses', { ...v, id_consultation: d }); return 'Demande envoyée au laboratoire.' }) },
  compte() { fenetre('Nouveau compte', `<label>Nom complet<input name="nom" required maxlength="80"></label><div class="g2"><label>Identifiant<input name="identifiant" required minlength="3" maxlength="40" autocomplete="off"></label><label>Mot de passe<input name="mot_de_passe" type="password" required minlength="8" autocomplete="new-password"></label></div><label>Profil<select name="role">${options(Object.entries(ROLES).map(([k, v]) => [k, v[0]]))}</select></label><label data-pour="medecin" hidden>Médecin<select name="inpe">${medecins()}</select></label><label data-pour="patient" hidden>Dossier du patient<input name="id_patient" placeholder="IPP-1003"></label>`, 'Créer le compte', async v => { await api('POST', 'comptes', v); return 'Compte créé.' }); const f = dlg.querySelector('form'); f.role.onchange = () => f.querySelectorAll('[data-pour]').forEach(x => x.hidden = x.dataset.pour != f.role.value) },
};
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-a]'); if (!b || attente) return;
  attente = b.dataset.a; b.setAttribute('aria-busy', 'true');
  const lent = setTimeout(() => dire('Un instant…'), 900);
  try { await ACTIONS[b.dataset.a](b.dataset.d) } catch (x) { dire(x.message, 1) } finally { attente = ''; clearTimeout(lent); b.removeAttribute('aria-busy'); if ($('#toast').textContent == 'Un instant…') dire('') }
});
document.addEventListener('submit', async e => {
  const f = e.target; if (dlg.contains(f)) return; e.preventDefault();
  const v = Object.fromEntries(new FormData(f));
  try {
    if (f.id == 'connexion') await connecter(v.identifiant, v.mot_de_passe);
    if (f.id == 'chercher') { recherche = v.q; await dessiner(1) }
    if (f.id == 'convertir') $('#res').textContent = (await api('POST', 'convertir', { sens: e.submitter?.value || 'hl7', texte: v.texte })).resultat;
    if (f.dataset.f == 'resultat') { await api('POST', 'resultats/' + f.dataset.d, v); dire('Résultat validé et transmis au médecin.'); dessiner(1) }
  } catch (x) { dire(x.message, 1) }
});
const clinique = brancher({ VUES, ACTIONS, api, esc, jour, court, tag, btn, tete, qui, table, bloc, org, options, medecins, fenetre, dire, aller, dessiner, sauver, etat: () => E, cible: () => cible, cache: () => cache, arabe: () => arabe });
addEventListener('hashchange', () => dessiner());

if (localStorage.jisr) {
  try { E = await api('GET', 'etat'); await dessiner() } catch (e) { if (e.code == 404) { delete localStorage.jisr; accueil() } else entree() }
} else accueil();
