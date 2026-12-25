"""Produit les diapositives de la présentation Jisr (project/)."""
import json, re
Z = json.load(open('z.json'))
IMG = json.load(open('img.json'))  # nom -> adresse de l'image
N, S = 17, []
APP, DEPOT = 'https://jisr.hisfate.workers.dev', 'https://github.com/hisfate-dev/sih-jisr'
A = lambda u, t: f'<a href="{u}">{t}</a>'
def nb(t):
    for u, w in (('« ', '«\u00a0'), (' »', '\u00a0»'), ('1er février', '1er\u00a0février'), (' :', '\u00a0:'), (' ?', '\u00a0?'), (' ;', '\u00a0;'), (' DH', '\u00a0DH')): t = t.replace(u, w)
    return re.sub(r'(\d) %', '\\1\u00a0%', t)
def s(id, corps, src='', sombre=False, cls=''):
    i = len(S) + 1; S.append(id)
    pied = '' if i == 1 else f'<div class="prog">{Z["prog"][round((i-2)*13/(N-2))][sombre]}</div>'
    so = f'<p class="source">{src}</p>' if src else ''
    open(f'project/slides/{id}.html', 'w').write(f'<section id="{id}" class="{cls}{" sombre" if sombre else ""}" data-transition="fade">\n{nb(corps)}\n{nb(so)}{pied}\n</section>')
def table(h, rows, cls=''):
    return f'<table class="{cls}"><tr>' + ''.join(f'<th>{x}</th>' for x in h) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table>'
def im(n, w, h, alt, c=''): return f'<img class="{c}" src="{IMG[n]}" width="{w}" height="{h}" alt="{alt}">'

M = 'https://medias24.com/2026/02/03/transfert-de-la-cnops-a-la-cnss-publiee-au-bo-voici-les-principales-dispositions-de-la-loi-54-23-1621903/'
D = 'https://drh.ma/transfert-amo-cnops-cnss-fevrier-2027/'
L = 'https://fr.le360.ma/societe/transfert-de-lamo-a-la-cnss-les-craintes-des-fonctionnaires-et-des-mutuelles-ravivees_AFW5KC5TZJD5TKSGBCGQW3VKRA/'

s('couverture', f'''<div class="logos">{im('um6ss', 660, 153, 'Université Mohammed VI des Sciences et de la Santé, Casablanca')}{im('esmise', 700, 139, 'École Supérieure Mohammed VI d’Ingénieurs en Sciences de la Santé')}</div>
<p class="mp">Mini-projet, Systèmes d’information hospitaliers</p>
<div class="marque">{im('logo', 250, 250, 'Logo Jisr Sehha : étoile de zellige, pont et battement de cœur')}<div><h1>Jisr Sehha</h1><p lang="ar" dir="rtl">جسر الصحة</p></div></div>
<p class="st">« Le pont de la santé » : la passerelle entre l’hôpital marocain et l’assurance maladie, au moment où la CNOPS passe le relais à la CNSS</p>
<div class="noms"><div><p class="et">Réalisé par</p><p class="n">SENHAJI Anas</p><p class="n">Abdalalim BAYAD</p></div><div><p class="et">Cours de</p><p class="n">Pr. EL MADANI Saad</p></div><div><p class="et">Filière</p><p class="n">Génie Digital en Santé</p><p>Année 2026-2027</p></div></div>''')

s('date', f'''<div class="moitie brique"><p class="quand">Jusqu’au 31 janvier 2027</p><p class="geant">CNOPS</p><p>gère l’assurance maladie obligatoire du secteur public.</p></div>
<div class="moitie emeraude"><p class="quand">À partir du 1er février 2027</p><p class="geant">CNSS</p><p>prend le relais, sans changer le régime ni le taux.</p></div>
<h2>Une loi change l’adresse de millions de feuilles de soins</h2>
<div class="g3"><div><h3>Loi 54.23</h3><p>Publiée au Bulletin officiel n° 7478 du 29 janvier 2026, en vigueur un an après.</p></div><div><h3>3 à 4 millions</h3><p>de bénéficiaires selon les sources, transférés sans démarche.</p></div><div><h3>Chaque hôpital</h3><p>doit envoyer ses feuilles au nouvel organisme dès le premier jour.</p></div></div>''',
  f'Sources : {A(M, "Médias24, 3 février 2026")} ; {A(D, "DRH.ma, 29 octobre 2026")} ; {A(L, "Le360, 30 octobre 2026")}')

s('change', '<h2>Le gestionnaire change, le régime et le taux restent</h2>' + table(['Sujet', 'Avant le 1er février', 'À partir du 1er février'], [
  ['Gestionnaire du secteur public', 'CNOPS', '<b class="v">CNSS</b>'],
  ['Régime et taux de prise en charge', 'AMO du secteur public', 'Les mêmes'],
  ['Enfant à charge qui étudie', 'Couvert jusqu’à 26 ans', '<b class="v">Couvert jusqu’à 30 ans</b>'],
  ['Étudiant, loi 116.12', 'Régime propre', '<b class="r">Régime abrogé</b> : parents ou AMO Tadamon'],
  ['Mutuelles', 'Conventions avec la CNOPS', 'Maintenues, transition de cinq ans au plus']], 't3')
  + '<p class="conc">Un SIH doit donc distinguer deux notions souvent confondues : le régime du patient et l’organisme qui le gère.</p>', f'Sources : {A(M, "Médias24, 3 février 2026")} ; {A(D, "DRH.ma, 29 octobre 2026")}')

s('demo', f'''<h2>Dès le 1er février, l’ancien circuit mène au rejet</h2>
<div class="trio"><div>{im('p1', 460, 388, 'Feuille de Mohammed EL IDRISSI, 900 DH, organisme CNOPS')}<h3>29 janvier</h3><p>Trois jours d’hôpital, 900 DH. L’organisme est la CNOPS.</p></div>
<div>{im('p2', 460, 474, 'La même feuille, cachet Rejetée par la CNOPS')}<h3>1er février, sans Jisr Sehha</h3><p>La feuille part encore à la CNOPS, qui n’est plus compétente.</p></div>
<div>{im('p3', 460, 474, 'La même feuille, cachet Acceptée par la CNSS')}<h3>1er février, avec Jisr Sehha</h3><p>Même feuille, même montant, bon organisme.</p></div></div>''',
  'Captures de l’application. Patient fictif, tarif de démonstration, réponses simulées.')

FL = '<svg class="fl" width="64" height="44" viewBox="0 0 64 44" data-alt="decorative"><path d="M2 22H58M40 4L59 22L40 40" fill="none" stroke="#fff" stroke-width="6"/></svg>'
s('solution', f'''<h2>Jisr Sehha, une seule porte de sortie pour l’hôpital</h2>
<div class="flux"><div class="col"><div class="bx"><h3>Admission</h3><p>Identité, droits, agenda</p></div><div class="bx"><h3>Médecin</h3><p>Consultation, ordonnance</p></div><div class="bx"><h3>Laboratoire, imagerie</h3><p>Analyses et images</p></div></div>
<div class="fx"><p>HL7 v2</p>{FL}</div>
<div class="coeur"><h3>Jisr Sehha</h3><ul><li>Lit le régime et la date</li><li>Choisit l’organisme</li><li>Fait sept contrôles</li><li>Laisse le diagnostic à l’hôpital</li><li>Traduit la feuille en FHIR</li></ul></div>
<div class="fx"><p>FHIR R4</p>{FL}</div>
<div class="col"><div class="bx brique"><h3>CNOPS</h3><p>Secteur public, jusqu’au 31 janvier</p></div><div class="bx emeraude"><h3>CNSS</h3><p>Secteur privé, et secteur public dès le 1er février</p></div></div></div>
<p class="conc">Le jour du transfert, l’hôpital ne change rien. Jisr Sehha change de destination à sa place.</p>''', sombre=True)

def paire(k, n1, d1, n2, d2, avis, c):
    a, b, sc = Z['paires'][k]
    return f'<div class="paire">{a}{b}<div><p class="sc {c}">{sc}<span> / 100</span></p><p><b>{avis}</b></p></div><p class="dp">{n1}, {d1}<br>{n2}, {d2}</p></div>'
s('identites', f'''<h2>Chaque identité dessine son zellige</h2>
<div class="zg"><div class="leg">{Z['grand'].replace('520', '400')}<p><b>Centre :</b> la carte nationale, 50 points</p><p><b>Coins :</b> la date de naissance, 25 points</p><p><b>Pétales :</b> le nom, 25 points au plus</p></div>
<div class="prs"><div class="tp"><p>Hôpital</p><p>CNSS</p></div>''' + paire(0, 'EL IDRISSI Mohammed', '1961', 'IDRISSI Mohamed', '1961', 'Concordance forte', 'v') + paire(1, 'TAZI Imane', '30/11/2004', 'TAZI Imane', '03/11/2004', 'À vérifier', 'o') + paire(2, 'OUAZZANI Karim', '1990', 'OUAZZANI Karim', '1983', 'Homonyme probable', 'r') + '''</div></div>''',
  'Une pièce vide marque une différence avec la fiche de l’hôpital. Le score propose, l’agent d’admission décide.')

s('controles', '<h2>Sept contrôles arrêtent l’erreur avant l’envoi</h2>' + table(['Contrôle', 'Question posée', 'Exemple retenu'], [
  ['Droits', 'Le patient est-il couvert le jour des soins ?', 'Étudiant à charge de 26 ans, avant le 1er février'],
  ['Organisme', 'Qui gère ce régime à la date d’envoi ?', 'Régime étudiant, après son abrogation'],
  ['Taux', 'Quelle part est prise en charge ?', 'Régime absent du prototype'],
  ['Accord préalable', 'La caisse a-t-elle accepté l’hospitalisation ?', 'Séjour sans accord, ou plus long que prévu'],
  ['Médecin', 'L’identifiant INPE a-t-il neuf chiffres ?', 'INPE incomplet'],
  ['Délai', 'Moins de 60 jours depuis les soins ?', 'Feuille du 10 novembre envoyée fin janvier'],
  ['Doublon', 'L’acte a-t-il déjà été réglé ?', 'Même consultation envoyée deux fois']], 't3')
  + '<p class="conc">Les feuilles prêtes partent ensemble, en un clic. Les autres affichent la raison du blocage.</p>',
  f'Taux et tarifs de démonstration, d’après la {A("https://www.cnss.ma/fr/content/que-couvre-lamo", "CNSS")} et {A("https://tarifmaroc.com", "TarifMaroc")}.')

s('profils', f'''<h2>Six profils, et chacun voit seulement son travail</h2>
<div class="pf">{table(['Profil', 'Ce qu’il fait', 'Ce qu’il ne voit pas'], [
  ['Admission', 'Patients, droits, rendez-vous, accords préalables', 'Données médicales'],
  ['Médecin', 'Dossiers, ordonnances, demandes, vidéo', 'Facturation'],
  ['Laboratoire et imagerie', 'Résultats, images et comptes rendus', 'Reste du dossier'],
  ['Facturation', 'Feuilles de soins, messages', 'Diagnostics'],
  ['Patient', 'Droits, rendez-vous, ordonnances, vidéo', 'Autres patients'],
  ['Direction', 'Transfert, journal, comptes', 'Dossiers']], 't3')}{im('arabe', 350, 700, 'Espace patient en arabe sur téléphone', 'tel')}</div>''',
  'Droits vérifiés par le serveur (erreur 403). Principes de la loi 09-08 : finalité, minimisation, sécurité. À droite, l’espace patient en arabe.')

s('pilotage', f'''<h2>La direction prépare le transfert patient par patient</h2>
<div class="ecr">{im('pilotage', 1150, 719, 'Écran de pilotage : trois jours avant le transfert, feuilles à envoyer, points à régler')}
<div class="notes"><div><h3>Une liste d’actions</h3><p>Droits à rétablir, droits qui s’ouvrent, identités à confirmer.</p></div><div><h3>Un ruban de dates</h3><p>Du rouge au vert : on change de jour et tout l’hôpital suit.</p></div><div><h3>Un journal scellé</h3><p>Chaque accès est lié au précédent. Une retouche se voit.</p></div></div></div>''', 'Capture de l’application, patients fictifs.')

s('imagerie', f'''<h2>La radio arrive dans le dossier, au format DICOM</h2>
<div class="ecr">{im('imagerie', 1150, 719, 'Visionneuse : radiographie du thorax simulée, réglages et compte rendu')}
<div class="notes"><div><h3>Un vrai fichier DICOM</h3><p>Créé par notre code Python, avec le nom, l’IPP et le type d’examen dans l’en-tête.</p></div><div><h3>Une visionneuse</h3><p>Luminosité, contraste, négatif, mesure en millimètres.</p></div><div><h3>Un circuit complet</h3><p>Demande HL7 du médecin, images, compte rendu, facturation.</p></div></div></div>''', 'Image dessinée par le programme, sans valeur médicale. Patient fictif.')

s('soins', f'''<h2>Prescrire sans danger, consulter à distance</h2>
<div class="duo"><div>{im('allergie', 780, 437, 'Ordonnance bloquée : amoxicilline chez une patiente allergique à la pénicilline')}<h3>L’ordonnance vérifie les allergies</h3><p>L’amoxicilline est bloquée pour une patiente allergique à la pénicilline. Un simple risque demande une justification écrite. L’ordonnance signée s’imprime.</p></div>
<div>{im('salle', 780, 488, 'Téléconsultation : la patiente à l’écran, le médecin en vignette, discussion écrite')}<h3>La téléconsultation relie deux navigateurs</h3><p>La patiente donne son accord, puis l’image et le son passent en direct. À la fin, la consultation est créée.</p></div></div>''', 'Règles d’allergie de démonstration. À droite, les deux caméras sont remplacées par des dessins.')

s('architecture', '''<h2>Une vraie application, la même en ligne et en local</h2>
<div class="arch"><div class="et"><p class="nm">Navigateur</p><div class="tu"><b>Interface web</b>, ordinateur et téléphone, français et arabe</div></div>
<div class="et"><p class="nm">API REST</p><div class="tu"><b>Python</b> : une adresse par ressource, un droit d’accès par profil, réponses en JSON</div></div>
<div class="et m"><p class="nm">Modules métier</p><div class="tu">HIS, LIS, PACS</div><div class="tu">Rendez-vous, vidéo</div><div class="tu">Droits, accords</div><div class="tu">Feuilles</div><div class="tu">Identités</div><div class="tu">HL7 et FHIR</div><div class="tu">Journal</div></div>
<div class="et b"><p class="nm">Base SQLite</p><div class="tu"><b>En local</b><br>module sqlite3 de Python, comme en TP</div><div class="tu"><b>En ligne</b><br>une base séparée par hôpital d’essai, chez Cloudflare</div></div></div>
<div class="g3"><div><h3>21 tables</h3><p>reliées par des clés étrangères, autour d’un identifiant patient unique.</p></div><div><h3>Comptes protégés</h3><p>Mots de passe hachés, sessions de 12 heures, blocage après cinq erreurs.</p></div><div><h3>Une règle, un fichier</h3><p>La bascule vers la CNSS tient dans un seul module.</p></div></div>''')

s('interop', '''<h2>HL7 dans l’hôpital, FHIR vers l’extérieur</h2>
<div class="code"><p>PID|1||<b>IPP-1002</b>^^^CH_JISR^PI||<b>EL IDRISSI^Mohammed</b>||<b>19610902</b>|<b>M</b></p></div>''' + table(['Champ HL7 v2', 'Ressource FHIR R4', 'Valeur traduite'], [
  ['PID-3', 'Patient.identifier', 'IPP-1002'], ['PID-5', 'Patient.name', 'EL IDRISSI, Mohammed'], ['PID-7', 'Patient.birthDate', '1961-09-02'], ['PID-8', 'Patient.gender', 'male']], 't3 mono')
  + '<p class="conc">La feuille part dans un lot Patient, Coverage et Claim. L’organisme répond par ClaimResponse.</p>',
  'Messages internes : ADT^A01 (admission), ORM^O01 (demande), ORU^R01 (résultat). Le convertisseur marche dans les deux sens.')

s('cours', '<h2>Chaque TP a trouvé sa place dans l’application</h2>' + table(['Vu en classe', 'Dans l’application'], [
  ['TP DPI : dossier patient avec SQLite', 'Patients, consultations, analyses et dossier du médecin'],
  ['TP 02 DIGI-SANTÉ : HIS et LIS', 'Demande d’analyse, résultat du laboratoire, retour au dossier'],
  ['TP 03 : HL7 et FHIR', 'Messages d’admission et d’analyse, convertisseur, accord préalable'],
  ['TD 02 : DICOM', 'Imagerie, visionneuse et en-tête du fichier'],
  ['TD 03 : RGPD et loi 09-08', 'Accès par profil, diagnostic non transmis, journal'],
  ['Cours : architectures de SIH', 'Modules séparés, standards et identifiant unique'],
  ['Cours : du SIH au système de santé', 'Ouverture de l’hôpital vers les organismes d’assurance']], 't2'))

s('essai', f'''<h2>Essayez Jisr Sehha en trois minutes</h2>
<p class="lien">{A(APP, 'jisr.hisfate.workers.dev')}</p>
<div class="pas">''' + ''.join(f'<div><p class="num">{i}</p><div><h3>{a}</h3><p>{b}</p></div></div>' for i, (a, b) in enumerate([
  ('Ouvrir', 'Cliquer sur « Ouvrir mon hôpital d’essai ». Aucune inscription.'),
  ('Entrer', 'Choisir le profil Facturation, puis la feuille de Mohammed EL IDRISSI.'),
  ('Basculer', 'Cliquer sur le 1er février dans le ruban : la CNOPS devient la CNSS.'),
  ('Rejeter', 'Cliquer sur « Envoyer sans Jisr Sehha » et lire le motif du rejet.'),
  ('Corriger', 'Cliquer sur « Corriger et renvoyer » : la CNSS accepte.'),
  ('Explorer', 'Changer de profil : Admission, Médecin, Direction, Patient en arabe.')], 1)) + f'''</div>
<p class="dep">Code source : {A(DEPOT, 'github.com/hisfate-dev/sih-jisr')}</p>''', sombre=True)

s('resultats', '''<h2>Ce qui est vérifié, ce qui reste à faire</h2>
<div class="deux"><div><p class="gros v">40 tests</p><p>du métier et de l’API, tous réussis :</p><ul><li>bascule, taux, rejet, délai et doublon</li><li>accès refusés, allergie, accord préalable</li><li>conversion HL7 et FHIR, aller et retour</li></ul><p class="gros v">47 contrôles</p><p>dans un vrai navigateur, réussis sur l’application en ligne, dont un appel vidéo.</p></div>
<div><h3>Limites du prototype</h3><ul><li>Réponses de la CNOPS et de la CNSS simulées</li><li>Patients et images fictifs, tarifs et taux simplifiés</li><li>Vidéo directe, parfois bloquée par certains réseaux</li><li>Aucun lien avec les vrais organismes</li></ul><h3 class="esp">Pour un usage réel</h3><ul><li>Référentiels officiels des deux organismes</li><li>Autorisation de la CNDP, hébergement de santé</li><li>Raccordement à la feuille de soins électronique, déjà pilotée à Kénitra</li></ul></div></div>''',
  f'Pilote de Kénitra : {A("https://medias24.com/2026/11/17/sante-youns-bjijou-face-aux-nombreux-chantiers-dun-secteur-en-pleine-transformation-1791696", "Médias24, 17 novembre 2026")}')

s('sources', '''<h2>Notre hypothèse et nos sources</h2>
<div class="deux"><div><h3>Notre lecture de la loi</h3><p>Une feuille envoyée à partir du 1er février part à la CNSS, même pour des soins de janvier, car la CNSS reprend les droits et obligations de la CNOPS. Pour la même raison, un accord préalable de la CNOPS reste valable.</p><p>Fin octobre 2026, aucun décret d’application n’était adopté. Si un texte précise la transition, un seul module est à corriger.</p></div>
<div><h3>Sources consultées</h3><ul>''' + ''.join(f'<li>{A(u, t)}</li>' for u, t in [(M, 'Médias24, dispositions de la loi 54.23, 3 février 2026'), (D, 'DRH.ma, transfert de l’AMO, 29 octobre 2026'), (L, 'Le360, craintes autour du transfert, 30 octobre 2026'), ('https://wafir.ma/fr/guide/loi-54-23-transfert-cnops-cnss-amo-fonctionnaires-2027', 'Wafir, décrets attendus, octobre 2026'), ('https://www.cnss.ma/fr/content/que-couvre-lamo', 'CNSS, ce que couvre l’AMO'), ('https://hl7.org/fhir/R4/', 'HL7, norme FHIR R4')]) + f'''</ul></div></div>
<div class="fin"><div class="logos2">{im('um6ss', 330, 77, 'UM6SS')}{im('esmise', 350, 70, 'École Supérieure Mohammed VI d’Ingénieurs en Sciences de la Santé')}</div><p><b>SENHAJI Anas</b> et <b>Abdalalim BAYAD</b><br>Filière Génie Digital en Santé</p></div>''')
assert len(S) == N, len(S)
json.dump({"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-25T16:30:00Z"}, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]}, "title": "Jisr Sehha, présentation du projet SIH", "order": S, "cover": "couverture",
  "sections": {"s1": {"description": "Le contexte et le problème", "start": "couverture"}, "s2": {"description": "La solution Jisr Sehha dans l’application", "start": "solution"}, "s3": {"description": "Comment c’est construit", "start": "architecture"}, "s4": {"description": "Essai, résultats et sources", "start": "essai"}},
  "faces": {"alexandria": {"family": "Alexandria", "href": "https://fonts.googleapis.com/css2?family=Alexandria:wght@400..800&display=swap"}, "rubik": {"family": "Rubik", "href": "https://fonts.googleapis.com/css2?family=Rubik:wght@400..700&display=swap"}, "jetbrains-mono": {"family": "JetBrains Mono", "href": "https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400..700&display=swap"}}, "designSystems": []},
  open('project/deck.json', 'w'), ensure_ascii=False, indent=1)
