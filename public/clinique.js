/* Imagerie, ordonnance, accord préalable et téléconsultation. */
import { zellige } from './zellige.js';

export function brancher({ VUES, ACTIONS, api, etat, cible, cache, esc, jour, court, tag, btn, tete, qui, table, bloc, org, options, medecins, fenetre, dire, aller, dessiner, sauver, arabe }) {
  const $ = s => document.querySelector(s);

  /* ---------- Imagerie ---------- */
  const etatExamen = e => tag(e.statut, { 'Interprété': 'ok', 'Images reçues': 'y' }[e.statut] || '');
  let V = null; // image ouverte dans la visionneuse

  /* Lit les éléments d'un fichier DICOM « Explicit VR Little Endian ». */
  function lireDicom(octets) {
    const vue = new DataView(octets.buffer), texte = new TextDecoder(), tags = {};
    let i = 132;
    while (i + 8 <= octets.length) {
      const cle = [0, 2].map(d => vue.getUint16(i + d, true).toString(16).padStart(4, '0')).join(','), vr = texte.decode(octets.subarray(i + 4, i + 6));
      const longue = ['OB', 'OW', 'SQ', 'UN', 'UT'].includes(vr), taille = longue ? vue.getUint32(i + 8, true) : vue.getUint16(i + 6, true);
      i += longue ? 12 : 8;
      tags[cle] = vr == 'US' ? vue.getUint16(i, true) : vr == 'OW' || vr == 'OB' ? octets.subarray(i, i + taille) : texte.decode(octets.subarray(i, i + taille)).replace(/[\0 ]+$/, '');
      i += taille;
    }
    return tags;
  }
  function peindre() {
    const c = $('#ecran'); if (!c || !V) return;
    const x = c.getContext('2d'), im = x.createImageData(V.l, V.h), bas = V.centre - V.largeur / 2;
    for (let i = 0; i < V.points.length; i++) {
      let g = (V.points[i] - bas) / V.largeur * 255; g = g < 0 ? 0 : g > 255 ? 255 : g; if (V.negatif) g = 255 - g;
      im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = g; im.data[i * 4 + 3] = 255;
    }
    x.putImageData(im, 0, 0);
    if (V.mesure.length) {
      x.strokeStyle = x.fillStyle = '#ffbe3d'; x.lineWidth = 1.5; x.beginPath(); V.mesure.forEach((p, i) => i ? x.lineTo(...p) : x.moveTo(...p)); x.stroke();
      V.mesure.forEach(p => x.fillRect(p[0] - 2, p[1] - 2, 4, 4));
    }
    $('#centre').value = V.centre; $('#largeur').value = V.largeur;
    $('#distance').textContent = V.mesure.length == 2 ? `Distance : ${Math.round(Math.hypot(V.mesure[0][0] - V.mesure[1][0], V.mesure[0][1] - V.mesure[1][1]) * V.pas)} mm` : V.mesure.length ? 'Cliquer sur le second point.' : 'Cliquer sur deux points de l’image pour mesurer.';
  }
  VUES.imagerie = async () => {
    const l = await api('GET', 'examens');
    return tete('Imagerie', 'Recevoir les images dans le PACS, puis rédiger le compte rendu. L’acte rejoint seul la feuille de soins.')
      + table(['Patient', 'Examen', 'Indication', 'État', ''], l.map(e => [qui(e), `<b>${esc(e.libelle)}</b><br><span class="mut pt">${e.modalite}, ${esc(e.numero)}</span>`, esc(e.indication), etatExamen(e),
        e.statut == 'Demandé' ? btn('images', 'Recevoir les images', e.id_examen, 'p') : btn('image', 'Ouvrir l’image', e.id_examen)]), 'Aucun examen demandé.');
  };
  VUES.image = async () => {
    const e = await api('GET', 'examens/' + cible()), octets = Uint8Array.from(atob(e.dicom), c => c.charCodeAt(0)), t = lireDicom(octets), px = t['7fe0,0010'];
    const points = new Uint16Array(px.slice().buffer), labo = etat().moi.role == 'labo';
    V = { octets, points, l: t['0028,0011'], h: t['0028,0010'], centre: +t['0028,1050'], largeur: +t['0028,1051'], pas: parseFloat(t['0028,0030']), negatif: false, mesure: [], nom: e.numero };
    V.depart = [V.centre, V.largeur]; setTimeout(peindre);
    const noms = { '0010,0010': 'Nom du patient', '0010,0020': 'Identifiant (IPP)', '0008,0060': 'Modalité', '0008,1030': 'Description', '0008,0020': 'Date de l’étude', '0008,0050': 'Numéro de demande', '0028,0010': 'Lignes', '0028,0011': 'Colonnes', '0020,000d': 'Identifiant de l’étude' };
    return `<div class="tete"><div class="qui" style="gap:20px">${zellige(e, 76)}<div><h1>${esc(e.libelle)}</h1><p class="mut">${esc(e.prenom)} ${esc(e.nom)}, ${esc(e.id_patient)}, le ${jour(e.date_examen)}</p></div></div>${labo ? btn('retourimagerie', 'Retour à la liste') : btn('dossier', 'Retour au dossier', e.id_patient)}</div>
<div class="visionneuse"><div class="cliche"><canvas id="ecran" width="${V.l}" height="${V.h}" role="img" aria-label="${esc(e.libelle)}, image simulée"></canvas><p>Image simulée, sans valeur médicale</p></div>
<div><div class="reglages"><label>Luminosité<input type="range" id="centre" min="0" max="4095"></label><label>Contraste<input type="range" id="largeur" min="200" max="4095" style="direction:rtl"></label><p class="mut pt" id="distance"></p><div class="acts">${btn('negatif', 'Négatif')}${btn('raz', 'Rétablir')}${btn('dcm', 'Télécharger le fichier DICOM')}</div></div>
<h2>Compte rendu</h2><p class="mut pt">Indication : ${esc(e.indication)}</p>${labo ? `<form data-f="cr" data-d="${e.id_examen}" style="margin-top:10px"><textarea name="compte_rendu" aria-label="Compte rendu" required maxlength="2000" rows="4">${esc(e.compte_rendu)}</textarea><button class="p" style="justify-self:start">${e.compte_rendu ? 'Modifier' : 'Valider'} le compte rendu</button></form>` : `<p style="margin-top:8px">${esc(e.compte_rendu || 'Pas encore rédigé.')}</p>`}
<h2 style="margin-top:28px">En-tête DICOM</h2><table class="tags"><tbody>${Object.entries(noms).map(([k, n]) => `<tr><td><code>(${k})</code></td><td>${n}</td><td>${esc(t[k])}</td></tr>`).join('')}</tbody></table></div></div>`;
  };
  document.addEventListener('input', e => { if (V && ['centre', 'largeur'].includes(e.target.id)) { V[e.target.id] = +e.target.value; peindre() } });
  document.addEventListener('click', e => {
    if (e.target.id != 'ecran' || !V) return;
    const r = e.target.getBoundingClientRect(), p = [(e.clientX - r.left) / r.width * V.l, (e.clientY - r.top) / r.height * V.h];
    V.mesure = V.mesure.length == 1 ? [V.mesure[0], p] : [p]; peindre();
  });
  document.addEventListener('submit', async e => {
    const f = e.target; if (f.dataset.f != 'cr' && f.dataset.f != 'mot') return;
    e.preventDefault(); const v = Object.fromEntries(new FormData(f));
    try {
      if (f.dataset.f == 'cr') { await api('PUT', 'examens/' + f.dataset.d, v); dire('Compte rendu transmis au médecin.'); dessiner(1) }
      else { f.reset(); converser(await api('POST', `salles/${S.id}/message`, v)) }
    } catch (x) { dire(x.message, 1) }
  });
  Object.assign(ACTIONS, {
    image(d) { aller('image', d) }, retourimagerie() { aller('imagerie') },
    async images(d) { await api('PUT', `examens/${d}/images`); dire('Images archivées dans le PACS. L’acte est ajouté à la feuille de soins.'); aller('image', d) },
    negatif() { V.negatif = !V.negatif; peindre() }, raz() { [V.centre, V.largeur] = V.depart; V.negatif = false; V.mesure = []; peindre() },
    dcm() { sauver(V.nom + '.dcm', 'application/dicom', V.octets) },
    imager(d) { fenetre('Demander un examen d’imagerie', `<label>Examen<select name="code">${options(etat().examens.map(x => [x.code, x.libelle]))}</select></label><label>Indication<textarea name="indication" required maxlength="300"></textarea></label>`, 'Envoyer à l’imagerie', async v => { await api('POST', 'examens', { ...v, id_consultation: d }); return 'Demande envoyée à l’imagerie.' }) },
  });

  /* ---------- Ordonnance ---------- */
  const papierOrdonnance = (p, c, o) => `<article class="papier ordonnance"><header><div><h2>Ordonnance</h2><p class="mut pt">N° ${String(o.id_ordonnance).padStart(5, '0')}, le ${jour(o.date)}</p></div><img src="logo.svg" width="64" height="64" alt=""></header>
<div class="parties"><p><b>${esc(c.medecin)}</b><br>${esc(c.specialite)}<br>INPE ${esc(c.inpe)}</p><p><b>${esc(p.prenom)} ${esc(p.nom)}</b><br>${p.age} ans, ${p.id_patient}<br>${p.allergies ? 'Allergies : ' + esc(p.allergies) : 'Aucune allergie connue'}</p></div>
<ol>${o.lignes.map(l => `<li><b>${esc(l.nom)}</b><br>${esc(l.posologie)}, pendant ${l.jours} jour${l.jours > 1 ? 's' : ''}</li>`).join('')}</ol><p class="signature">Signature et cachet</p><p class="mut pt">Document fictif, sans valeur médicale. Ne permet pas d’obtenir un médicament.</p></article>`;
  VUES.ordonnance = async () => {
    const [ipp, id] = cible().split('_'), patient = etat().moi.role == 'patient', p = await api('GET', patient ? 'mon-espace' : 'dossiers/' + encodeURIComponent(ipp));
    const c = p.consultations.find(x => x.ordonnances.some(o => o.id_ordonnance == id)); if (!c) throw Error('Ordonnance introuvable.');
    return `<div class="acts sans-papier" style="margin-bottom:24px">${btn('imprimer', 'Imprimer', '', 'p')}${patient ? btn('monespace', 'Retour à mon espace') : btn('dossier', 'Retour au dossier', ipp)}</div>` + papierOrdonnance(p, c, c.ordonnances.find(o => o.id_ordonnance == id));
  };
  const ligneMedicament = () => `<fieldset class="medicament"><label>Médicament<select data-m="code"><option value="">Choisir</option>${options(etat().medicaments.map(m => [m.code, m.nom]))}</select></label><label>Posologie<input data-m="posologie" maxlength="200" placeholder="1 comprimé matin et soir"></label><label>Jours<input data-m="jours" type="number" min="1" max="180" value="7"></label></fieldset>`;
  const lignesSaisies = f => [...f.querySelectorAll('.medicament')].map(x => Object.fromEntries([...x.querySelectorAll('[data-m]')].map(c => [c.dataset.m, c.value]))).filter(l => l.code);
  Object.assign(ACTIONS, {
    monespace() { aller('espace') }, ordonnance(d) { aller('ordonnance', d) },
    lignemedicament() { $('#lignes').insertAdjacentHTML('beforeend', ligneMedicament()) },
    prescrire(d) {
      const p = cache().dossier; let creee;
      fenetre('Ordonnance', `<div class="box ${p.allergies ? 'ko' : ''}"><b>Allergies :</b> ${esc(p.allergies || 'aucune connue')}</div><div id="lignes">${ligneMedicament()}</div><button type="button" class="lien" data-a="lignemedicament" style="justify-self:start">Ajouter un médicament</button><div id="alertes" role="alert"></div><label id="justif" hidden>Justification<input name="justification" maxlength="300"></label>`, 'Signer l’ordonnance', async v => {
        const lignes = lignesSaisies($('#dlg form')); if (!lignes.length) throw Error('Choisir au moins un médicament.');
        creee = await api('POST', 'ordonnances', { id_consultation: d, lignes, justification: v.justification });
        setTimeout(() => aller('ordonnance', p.id_patient + '_' + creee.id_ordonnance)); return 'Ordonnance signée.';
      });
      const f = $('#dlg form');
      f.onchange = async e => {
        if (e.target.dataset.m != 'code') return;
        const lignes = lignesSaisies(f); let a = [];
        try { a = lignes.length ? await api('POST', 'ordonnances/verifier', { id_consultation: d, lignes }) : [] } catch (x) { a = [{ niveau: 'interdit', medicament: '', texte: x.message }] }
        $('#alertes').innerHTML = a.map(x => `<div class="alerte ${x.niveau}"><b>${x.niveau == 'interdit' ? 'Bloqué' : 'Prudence'}</b><span>${x.medicament ? esc(x.medicament) + ' : ' : ''}${esc(x.texte)}</span></div>`).join('');
        const bloque = a.some(x => x.niveau == 'interdit'); f.querySelector('button.p').disabled = bloque; $('#justif').hidden = !a.length || bloque;
      };
    },
    allergies() { const p = cache().dossier; fenetre('Allergies et antécédents', `<label>Allergies, séparées par des virgules<input name="allergies" maxlength="200" value="${esc(p.allergies)}"></label><label>Antécédents<input name="antecedents" maxlength="300" value="${esc(p.antecedents)}"></label><p class="mut pt">Les alertes automatiques reconnaissent la pénicilline, l’amoxicilline et l’aspirine.</p>`, 'Enregistrer', async v => { await api('PUT', 'dossiers/' + p.id_patient, v); return 'Dossier mis à jour.' }) },
  });

  /* ---------- Accord préalable ---------- */
  VUES.accords = async () => {
    const r = cache().accords = await api('GET', 'accords');
    return tete('Accords préalables', 'La caisse se prononce avant une hospitalisation. Le soin n’est jamais bloqué : seule la feuille attend.', btn('accord', 'Demander un accord', '', 'p'))
      + (r.attente.length ? bloc('Hospitalisations sans accord', table(['Patient', 'Entrée', 'Situation', ''], r.attente.map(c => [qui(c, c.id_patient), court(c.date_soin), esc(c.detail), btn('accord', 'Demander l’accord', c.id_consultation, 'p')]), '')) : '')
      + bloc('Demandes', table(['Patient', 'Séjour prévu', 'Organisme', 'Réponse simulée'], r.accords.map(a => [qui(a, a.id_patient), `${a.jours} jour${a.jours > 1 ? 's' : ''} à partir du ${court(a.date_prevue)}`, org(a.destinataire) + (a.destinataire == 'CNOPS' && etat().jours <= 0 && a.statut == 'Accordé' ? ' ' + tag('repris par la CNSS', 'CNSS') : ''), `${tag(a.statut, a.statut == 'Accordé' ? 'ok' : 'ko')}<br><span class="mut pt">${esc(a.numero || a.motif)}</span>`]), 'Aucune demande.'));
  };
  ACTIONS.accord = async d => {
    const l = await api('GET', 'patients'), c = d && cache().accords.attente.find(x => x.id_consultation == d), E = etat();
    fenetre('Demander un accord préalable', `<label>Patient<select name="id_patient">${options(l.map(p => [p.id_patient, `${p.nom} ${p.prenom}, ${p.gestionnaire || 'aucun organisme'}`]), c?.id_patient)}</select></label><label>Médecin<select name="inpe">${medecins()}</select></label><div class="g2"><label>Date d’entrée<input type="date" name="date_prevue" required value="${c?.date_soin || E.date}" ${c ? 'readonly' : `min="${E.date}"`} max="2027-06-30"></label><label>Durée en jours<input type="number" name="jours" min="1" max="60" required value="${c?.jours || 3}"></label></div><p class="mut pt">Le diagnostic n’est pas transmis. Pour l’essai, un séjour de plus de 15 jours est refusé.</p>`, 'Envoyer la demande', async v => {
      const r = await api('POST', 'accords', v); return r.statut == 'Accordé' ? `La ${r.destinataire} donne son accord : ${r.numero}.` : `La ${r.destinataire} refuse. ${r.motif}`;
    });
    if (c) $('#dlg [name=inpe]').value = c.inpe;
  };

  /* ---------- Téléconsultation ---------- */
  let S = null; // salle ouverte dans cette page
  const t = (f, a) => arabe() && etat().moi.role == 'patient' ? a : f;
  function quitter() { if (!S) return; clearTimeout(S.minuteur); S.pc?.close(); S.flux?.getTracks().forEach(x => x.stop()); S = null }
  function converser(r) {
    const c = $('#mots'); if (!c || c.childElementCount == r.messages.length) return;
    c.innerHTML = r.messages.map(m => `<p class="${m.role == etat().moi.role ? 'moi-meme' : ''}"><span class="mut pt">${m.role == 'medecin' ? esc(r.medecin) : esc(r.prenom)}, ${m.heure} UTC</span><br>${esc(m.texte)}</p>`).join(''); c.scrollTop = 1e6;
  }
  const situation = x => { const e = $('#situation'); if (e) e.textContent = x };
  function liaison() {
    S.pc?.close();
    const pc = S.pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.cloudflare.com:3478' }] }), distant = new MediaStream();
    $('#distant').srcObject = distant; pc.ontrack = e => distant.addTrack(e.track);
    pc.onconnectionstatechange = () => { const v = $('#distant'); v?.classList.toggle('la', pc.connectionState == 'connected'); situation({ connected: t('En ligne', 'متصل'), failed: t('La vidéo ne passe pas sur ce réseau. Continuer par écrit.', 'الفيديو غير متاح على هذه الشبكة. يمكن المتابعة كتابة.'), disconnected: t('L’autre personne s’est déconnectée.', 'انقطع اتصال الطرف الآخر.') }[pc.connectionState] || t('Connexion…', 'جار الاتصال…')) };
    S.flux?.getTracks().forEach(x => pc.addTrack(x, S.flux));
    return pc;
  }
  const complete = pc => new Promise(ok => { if (pc.iceGatheringState == 'complete') return ok(); const fin = setTimeout(ok, 3000); pc.onicegatheringstatechange = () => { if (pc.iceGatheringState == 'complete') { clearTimeout(fin); ok() } } });
  async function suivre() {
    const s = S; if (!s) return;
    try {
      const r = await api('GET', 'salles/' + s.id); if (S != s) return;
      converser(r);
      if (!r.ouverte) { quitter(); return dessiner(1) }
      if (s.role == 'medecin' && r.entree > s.entree) {
        s.entree = r.entree; const pc = liaison();
        for (const g of ['audio', 'video']) if (!s.flux?.getTracks().some(x => x.kind == g)) pc.addTransceiver(g, { direction: 'recvonly' });
        await pc.setLocalDescription(await pc.createOffer()); await complete(pc);
        await api('POST', `salles/${s.id}/signal`, { description: pc.localDescription.sdp });
      } else if (s.role == 'medecin' && r.reponse && s.pc?.signalingState == 'have-local-offer') await s.pc.setRemoteDescription({ type: 'answer', sdp: r.reponse });
      else if (s.role == 'patient' && r.offre && r.numero > s.numero) {
        s.numero = r.numero; const pc = liaison(); await pc.setRemoteDescription({ type: 'offer', sdp: r.offre });
        await pc.setLocalDescription(await pc.createAnswer()); await complete(pc);
        await api('POST', `salles/${s.id}/signal`, { description: pc.localDescription.sdp, numero: r.numero });
      }
    } catch (x) { if (S == s) situation(x.message) }
    if (S == s) s.minuteur = setTimeout(suivre, 1500);
  }
  VUES.salle = async () => {
    quitter();
    const r = await api('GET', 'salles/' + cible()), med = etat().moi.role == 'medecin', heure = r.debut.slice(11);
    const autre = med ? `${esc(r.prenom)} ${esc(r.nom)}` : esc(r.medecin);
    const haut = `<div class="tete"><div class="qui" style="gap:20px">${zellige(r, 76)}<div><h1>${t('Téléconsultation', 'استشارة عن بعد')}</h1><p class="mut">${autre}, ${jour(r.debut)}, ${heure}</p></div></div>${med ? '' : btn('monespace', t('Retour à mon espace', 'العودة إلى فضائي'))}</div>`;
    const cadre = c => `<div ${t('', 'lang="ar" dir="rtl"')}>${haut}${c}</div>`;
    if (!r.ouverte) return cadre(`<p class="box">${r.statut == 'Prévu' ? t('La salle ouvre le jour du rendez-vous.', 'تفتح القاعة يوم الموعد.') : t('Cette téléconsultation est terminée.', 'انتهت هذه الاستشارة.')}</p>`);
    return cadre(`<div class="salle"><div class="scene"><video id="distant" autoplay playsinline></video><video id="local" autoplay playsinline muted></video><p id="situation" role="status">${med ? 'Ouvrir la salle pour accueillir le patient.' : t('Votre médecin vous attend.', 'طبيبك في انتظارك.')}</p></div>
<div class="fil"><div id="mots" aria-live="polite"></div><form data-f="mot" id="ecrire" hidden><input name="texte" required maxlength="500" aria-label="${t('Message', 'رسالة')}" placeholder="${t('Écrire un message', 'اكتب رسالة')}"><button>${t('Envoyer', 'إرسال')}</button></form></div></div>
<div id="porte">${med ? '' : `<label class="accord"><input type="checkbox" id="oui"> <span>${t('J’accepte cette consultation à distance. La vidéo n’est pas enregistrée.', 'أوافق على هذه الاستشارة عن بعد. لا يتم تسجيل الفيديو.')}</span></label>`}<div class="acts">${btn('entrersalle', med ? 'Ouvrir la salle' : t('Entrer dans la salle', 'دخول القاعة'), r.id_rdv, 'p')}</div></div>
<div class="acts" id="commandes" hidden>${btn('micro', t('Couper le micro', 'كتم الصوت'))}${btn('camera', t('Couper la caméra', 'إيقاف الكاميرا'))}${med ? btn('terminer', 'Terminer et rédiger le compte rendu', r.id_rdv, 'p') : ''}</div>`);
  };
  Object.assign(ACTIONS, {
    salle(d) { aller('salle', d) },
    async entrersalle(d) {
      const role = etat().moi.role, r = await api('POST', `salles/${d}/entrer`, { consentement: !!$('#oui')?.checked });
      S = { id: d, role, entree: 0, numero: r.numero }; const s = S;
      $('#porte').hidden = true; $('#ecrire').hidden = $('#commandes').hidden = false; converser(r);
      situation(role == 'medecin' ? 'En attente du patient…' : t('En attente du médecin…', 'في انتظار الطبيب…'));
      try { s.flux = await navigator.mediaDevices.getUserMedia({ video: { width: 640 }, audio: true }) } catch { dire(t('Caméra ou micro indisponible. La discussion écrite reste ouverte.', 'الكاميرا أو الميكروفون غير متاح. يمكن المتابعة كتابة.')) }
      if (S != s) return s.flux?.getTracks().forEach(x => x.stop());
      if (s.flux) { $('#local').srcObject = s.flux; $('#local').classList.add('la') }
      suivre();
    },
    micro() { basculer('getAudioTracks', '[data-a=micro]', ['Couper le micro', 'Rouvrir le micro'], ['كتم الصوت', 'تشغيل الصوت']) },
    camera() { basculer('getVideoTracks', '[data-a=camera]', ['Couper la caméra', 'Rouvrir la caméra'], ['إيقاف الكاميرا', 'تشغيل الكاميرا']) },
    async terminer(d) { const r = await api('POST', `salles/${d}/terminer`); quitter(); dire('Téléconsultation terminée. La consultation et la feuille de soins sont ouvertes.'); aller('dossier', r.id_patient) },
  });
  function basculer(pistes, bouton, fr, ar) {
    const l = S?.flux?.[pistes]() || []; if (!l.length) return dire(t('Aucun appareil actif.', 'لا يوجد جهاز نشط.'));
    const actif = !l[0].enabled; l.forEach(x => x.enabled = actif); $(bouton).textContent = t(fr[+!actif], ar[+!actif]);
  }

  /* Morceaux ajoutés au dossier et à l'espace du patient. */
  return {
    quitter,
    dansConsultation: (p, c) => c.examens.map(e => `<p>${esc(e.libelle)} : ${etatExamen(e)} ${e.statut == 'Demandé' ? '' : `<button type="button" class="lien" data-a="image" data-d="${e.id_examen}">Voir l’image</button>`}${e.compte_rendu ? `<br><span class="mut">${esc(e.compte_rendu)}</span>` : ''}</p>`).join('')
      + c.ordonnances.map(o => `<p>Ordonnance du ${court(o.date)} : ${o.lignes.map(l => esc(l.nom.split(',')[0])).join(', ')} <button type="button" class="lien" data-a="ordonnance" data-d="${p.id_patient}_${o.id_ordonnance}">Ouvrir</button></p>`).join(''),
    boutons: c => btn('imager', 'Demander une imagerie', c.id_consultation) + btn('prescrire', 'Faire une ordonnance', c.id_consultation),
    dansEspace(p) {
      const o = p.consultations.flatMap(c => c.ordonnances), x = p.consultations.flatMap(c => c.examens);
      return bloc(t('Mes ordonnances', 'وصفاتي الطبية'), o.map(y => `<p>${esc(court(y.date))} : ${y.lignes.map(l => esc(l.nom.split(',')[0])).join(', ')} ${btn('ordonnance', t('Ouvrir', 'فتح'), p.id_patient + '_' + y.id_ordonnance, 'lien')}</p>`).join('') || `<p class="mut">${t('Aucune ordonnance.', 'لا توجد وصفات.')}</p>`)
        + (x.length ? bloc(t('Mon imagerie', 'صوري الطبية'), x.map(e => `<p>${esc(e.libelle)} : ${e.compte_rendu ? esc(e.compte_rendu) : tag(t('En attente', 'في الانتظار'), 'y')}</p>`).join('')) : '');
    },
  };
}
