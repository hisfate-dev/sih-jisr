"""Tables SQLite et données fictives de départ."""
from modules import accords, comptes, fse, his, imagerie, journal, rendezvous

TABLES = """
CREATE TABLE IF NOT EXISTS Parametre (cle TEXT PRIMARY KEY, valeur TEXT);
CREATE TABLE IF NOT EXISTS Patient (
    id_patient TEXT PRIMARY KEY,            -- IPP, identifiant permanent du patient
    nom TEXT NOT NULL, prenom TEXT NOT NULL,
    date_naissance TEXT NOT NULL, sexe TEXT NOT NULL CHECK (sexe IN ('F','M')),
    cin TEXT, telephone TEXT, ville TEXT, allergies TEXT DEFAULT '', antecedents TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS Affiliation (
    id_patient TEXT PRIMARY KEY REFERENCES Patient(id_patient),
    regime TEXT NOT NULL CHECK (regime IN ('PUBLIC','PRIVE','ETUDIANT')),
    matricule TEXT NOT NULL, qualite TEXT NOT NULL CHECK (qualite IN ('assuré','conjoint','enfant','étudiant')),
    ald INTEGER DEFAULT 0, certificat INTEGER DEFAULT 0, mutuelle TEXT DEFAULT '',
    matricule_cnss TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS Professionnel (
    inpe TEXT PRIMARY KEY, nom TEXT NOT NULL, specialite TEXT NOT NULL, code_acte TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS Consultation (
    id_consultation INTEGER PRIMARY KEY AUTOINCREMENT,
    id_patient TEXT NOT NULL REFERENCES Patient(id_patient),
    inpe TEXT NOT NULL REFERENCES Professionnel(inpe),
    date_soin TEXT NOT NULL, type TEXT NOT NULL CHECK (type IN ('AMBULATOIRE','HOSPITALISATION')),
    motif TEXT, observation TEXT DEFAULT '', diagnostic TEXT DEFAULT '', prescription TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS Analyse (
    id_analyse INTEGER PRIMARY KEY AUTOINCREMENT,
    id_consultation INTEGER NOT NULL REFERENCES Consultation(id_consultation),
    code TEXT NOT NULL REFERENCES Tarif(code), statut TEXT NOT NULL DEFAULT 'Demandée',
    valeur REAL, date_resultat TEXT);
CREATE TABLE IF NOT EXISTS Tarif (
    code TEXT PRIMARY KEY, libelle TEXT NOT NULL, tnr REAL NOT NULL,
    unite TEXT, mini REAL, maxi REAL, loinc TEXT);
CREATE TABLE IF NOT EXISTS Feuille (
    id_feuille TEXT PRIMARY KEY, id_consultation INTEGER NOT NULL REFERENCES Consultation(id_consultation),
    statut TEXT NOT NULL DEFAULT 'À envoyer', destinataire TEXT, date_envoi TEXT,
    montant_amo REAL, motif_rejet TEXT);
CREATE TABLE IF NOT EXISTS Acte (
    id_acte INTEGER PRIMARY KEY AUTOINCREMENT,
    id_feuille TEXT NOT NULL REFERENCES Feuille(id_feuille),
    code TEXT NOT NULL REFERENCES Tarif(code), quantite INTEGER NOT NULL DEFAULT 1, montant REAL NOT NULL);
CREATE TABLE IF NOT EXISTS Message (
    id_message INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, emetteur TEXT, destinataire TEXT,
    standard TEXT, type TEXT, contenu TEXT, reference TEXT);
CREATE TABLE IF NOT EXISTS IdentiteCnss (
    id INTEGER PRIMARY KEY AUTOINCREMENT, matricule TEXT, nom TEXT, prenom TEXT,
    date_naissance TEXT, cin TEXT, decision TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS RendezVous (
    id_rdv INTEGER PRIMARY KEY AUTOINCREMENT,
    id_patient TEXT NOT NULL REFERENCES Patient(id_patient),
    inpe TEXT NOT NULL REFERENCES Professionnel(inpe),
    debut TEXT NOT NULL,                     -- AAAA-MM-JJTHH:MM
    motif TEXT NOT NULL,
    statut TEXT NOT NULL DEFAULT 'Prévu' CHECK (statut IN ('Prévu','Venu','Annulé')));
CREATE TABLE IF NOT EXISTS Examen (
    id_examen INTEGER PRIMARY KEY AUTOINCREMENT,
    id_consultation INTEGER NOT NULL REFERENCES Consultation(id_consultation),
    code TEXT NOT NULL REFERENCES Tarif(code), numero TEXT NOT NULL, etude_uid TEXT NOT NULL,
    indication TEXT NOT NULL, compte_rendu TEXT DEFAULT '', date_demande TEXT, date_examen TEXT,
    statut TEXT NOT NULL DEFAULT 'Demandé' CHECK (statut IN ('Demandé','Images reçues','Interprété')));
CREATE TABLE IF NOT EXISTS Ordonnance (
    id_ordonnance INTEGER PRIMARY KEY AUTOINCREMENT,
    id_consultation INTEGER NOT NULL REFERENCES Consultation(id_consultation), date TEXT NOT NULL, justification TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS LigneOrdonnance (
    id_ligne INTEGER PRIMARY KEY AUTOINCREMENT,
    id_ordonnance INTEGER NOT NULL REFERENCES Ordonnance(id_ordonnance),
    code TEXT NOT NULL, posologie TEXT NOT NULL, jours INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS Accord (
    id_accord INTEGER PRIMARY KEY AUTOINCREMENT,
    id_patient TEXT NOT NULL REFERENCES Patient(id_patient),
    id_consultation INTEGER REFERENCES Consultation(id_consultation),
    inpe TEXT NOT NULL REFERENCES Professionnel(inpe), jours INTEGER NOT NULL,
    date_prevue TEXT NOT NULL, date_demande TEXT NOT NULL, destinataire TEXT NOT NULL,
    statut TEXT NOT NULL CHECK (statut IN ('Accordé','Refusé')), numero TEXT DEFAULT '', motif TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS Teleconsultation (
    id_rdv INTEGER PRIMARY KEY REFERENCES RendezVous(id_rdv),
    consentement INTEGER DEFAULT 0, entree INTEGER DEFAULT 0, numero INTEGER DEFAULT 0,
    offre TEXT DEFAULT '', reponse TEXT DEFAULT '',  -- mise en relation WebRTC, effacée à la fin
    id_consultation INTEGER REFERENCES Consultation(id_consultation));
CREATE TABLE IF NOT EXISTS TeleMessage (
    id_message INTEGER PRIMARY KEY AUTOINCREMENT,
    id_rdv INTEGER NOT NULL REFERENCES Teleconsultation(id_rdv), role TEXT NOT NULL, heure TEXT NOT NULL, texte TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS Utilisateur (
    identifiant TEXT PRIMARY KEY, nom TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admission','medecin','labo','facturation','patient','direction')),
    sel TEXT NOT NULL, empreinte TEXT NOT NULL,  -- PBKDF2-SHA256, jamais le mot de passe
    inpe TEXT DEFAULT '', id_patient TEXT DEFAULT '',
    actif INTEGER DEFAULT 1, echecs INTEGER DEFAULT 0, bloque_jusqua INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS Session (
    empreinte TEXT PRIMARY KEY,              -- SHA-256 du jeton placé dans le cookie
    identifiant TEXT NOT NULL REFERENCES Utilisateur(identifiant), expire INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS Journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT, horodatage TEXT, role TEXT, action TEXT, objet TEXT,
    precedente TEXT, empreinte TEXT);
"""

# Tarifs de démonstration : C, CS, Z et F viennent de la grille conventionnelle de 2006,
# les analyses sont calculées avec B = 1,10 DH, les prix d'imagerie sont inventés. À remplacer par les référentiels officiels.
TARIFS = [
    ("C", "Consultation de médecine générale", 80, None, None, None, None),
    ("CS", "Consultation spécialisée", 150, None, None, None, None),
    ("F", "Journée d’hospitalisation", 300, None, None, None, None),
    ("GLY", "Glycémie à jeun (B30)", 33, "g/L", 0.70, 1.10, "1558-6"),
    ("HBA1C", "Hémoglobine glyquée (B100)", 110, "%", 4.0, 6.0, "4548-4"),
    ("CREA", "Créatinine (B30)", 33, "mg/L", 6.0, 12.0, None),
    ("TSH", "TSH (B250)", 275, "mUI/L", 0.4, 4.0, "3016-3"),
    ("RXT", "Radiographie du thorax", 150, None, None, None, None),
    ("SCT", "Scanner abdominal", 1000, None, None, None, None),
    ("IRM", "IRM cérébrale", 2000, None, None, None, None),
]
PROFESSIONNELS = [
    ("000000101", "Dr Leïla Berrada", "Médecine générale", "C"),
    ("000000102", "Dr Anouar Sefrioui", "Endocrinologie", "CS"),
    ("000000103", "Dr Hind Mernissi", "Cardiologie", "CS"),
]
PATIENTS = [  # patients entièrement fictifs
    ("IPP-1001", "BENNANI", "Salma", "1972-04-18", "F", "ZZ100001", "Settat", "Pénicilline", "Hypothyroïdie"),
    ("IPP-1002", "EL IDRISSI", "Mohammed", "1961-09-02", "M", "ZZ100002", "Casablanca", "", "Diabète de type 2"),
    ("IPP-1003", "OUAZZANI", "Karim", "1990-06-25", "M", "ZZ100003", "Casablanca", "", ""),
    ("IPP-1004", "BENNANI", "Yassine", "2000-03-10", "M", "ZZ100004", "Settat", "", "Asthme"),
    ("IPP-1005", "TAZI", "Imane", "2004-11-30", "F", "ZZ100005", "Rabat", "", ""),
    ("IPP-1006", "AIT LAHCEN", "Fatima", "1958-01-07", "F", "", "Béni Mellal", "", "Hypertension artérielle"),
    ("IPP-1007", "CHRAIBI", "Nadia", "1979-08-14", "F", "ZZ100007", "Berrechid", "Aspirine", "Diabète de type 1"),
    ("IPP-1008", "AMRANI", "Omar", "1986-12-03", "M", "ZZ100008", "Settat", "", ""),
]
AFFILIATIONS = [
    ("IPP-1001", "PUBLIC", "PUB-700101", "assuré", 0, 0, "MGEN"),
    ("IPP-1002", "PUBLIC", "PUB-700102", "assuré", 1, 0, "MGPAP"),
    ("IPP-1003", "PRIVE", "PRV-900103", "assuré", 0, 0, ""),
    ("IPP-1004", "PUBLIC", "PUB-700101", "enfant", 0, 1, "MGEN"),
    ("IPP-1005", "ETUDIANT", "ETU-500105", "étudiant", 0, 1, ""),
    ("IPP-1006", "PUBLIC", "PUB-700106", "conjoint", 0, 0, "OMFAM"),
    ("IPP-1007", "PRIVE", "PRV-900107", "assuré", 1, 0, ""),
    ("IPP-1008", "PRIVE", "PRV-900108", "assuré", 0, 0, ""),
]
RENDEZ_VOUS = [
    ("IPP-1001", "000000101", "2027-01-29T14:00", "Renouvellement du traitement", "video"),
    ("IPP-1006", "000000103", "2027-01-29T09:00", "Suivi de tension"),
    ("IPP-1007", "000000102", "2027-01-29T10:30", "Contrôle du diabète"),
    ("IPP-1005", "000000101", "2027-01-29T11:00", "Certificat médical"),
    ("IPP-1001", "000000102", "2027-02-01T09:30", "Résultat de la TSH"),
    ("IPP-1002", "000000102", "2027-02-01T10:00", "Suivi après hospitalisation"),
    ("IPP-1008", "000000101", "2027-02-02T08:30", "Lombalgie"),
]
IDENTITES_CNSS = [
    ("PRV-880011", "BENNANI", "Salma", "1972-04-18", "ZZ100001"),
    ("PRV-880012", "IDRISSI", "Mohamed", "1961-09-02", "ZZ100002"),
    ("PRV-880016", "AITLAHCEN", "Fatema", "1958-01-07", ""),
    ("PRV-880013", "OUAZZANI", "Karim", "1983-02-11", "ZZ200413"),
    ("PRV-880015", "TAZI", "Imane", "2004-11-03", "ZZ100005"),
]


def creer_tables(connexion):
    connexion.executescript(TABLES)


def mettre_a_niveau(connexion):
    """Ajoute à un espace déjà ouvert les tables et les tarifs apparus depuis sa création."""
    if connexion.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='TeleMessage'").fetchone():
        return
    creer_tables(connexion)
    for tarif in TARIFS:
        connexion.execute("INSERT OR IGNORE INTO Tarif VALUES (?,?,?,?,?,?,?)", tarif)
    connexion.execute("""INSERT INTO Accord (id_patient,id_consultation,inpe,jours,date_prevue,date_demande,destinataire,statut,numero)
        SELECT id_patient, id_consultation, inpe, 60, date_soin, date_soin, 'CNOPS', 'Accordé', 'AP-REPRISE' FROM Consultation WHERE type='HOSPITALISATION'""")


def est_vide(connexion):
    return connexion.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='Patient'").fetchone()[0] == 0


def vider(connexion):
    """Efface l'activité et les patients. Les comptes et les sessions restent."""
    for table in ("TeleMessage", "Teleconsultation", "LigneOrdonnance", "Ordonnance", "Examen", "Accord", "Acte", "Feuille", "Analyse", "Consultation", "RendezVous", "Affiliation", "Message",
                  "IdentiteCnss", "Journal", "Patient", "Tarif", "Professionnel", "Parametre"):
        connexion.execute(f"DELETE FROM {table}")
    connexion.execute("DELETE FROM sqlite_sequence")


def remplir(connexion):
    ajouter = connexion.executemany
    ajouter("INSERT INTO Tarif VALUES (?,?,?,?,?,?,?)", TARIFS)
    ajouter("INSERT INTO Professionnel VALUES (?,?,?,?)", PROFESSIONNELS)
    ajouter("INSERT INTO Patient (id_patient,nom,prenom,date_naissance,sexe,cin,ville,allergies,antecedents)"
            " VALUES (?,?,?,?,?,?,?,?,?)", PATIENTS)
    ajouter("INSERT INTO Affiliation (id_patient,regime,matricule,qualite,ald,certificat,mutuelle)"
            " VALUES (?,?,?,?,?,?,?)", AFFILIATIONS)
    ajouter("INSERT INTO IdentiteCnss (matricule,nom,prenom,date_naissance,cin) VALUES (?,?,?,?,?)", IDENTITES_CNSS)

    def date_du_jour(valeur):
        connexion.execute("INSERT OR REPLACE INTO Parametre VALUES ('date', ?)", (valeur,))

    # Activité passée : des feuilles déjà réglées, pour alimenter le pilotage
    passe = [("2027-01-05", "IPP-1001", "000000101"), ("2027-01-06", "IPP-1003", "000000101"),
             ("2027-01-07", "IPP-1006", "000000103"), ("2027-01-11", "IPP-1007", "000000102"),
             ("2027-01-13", "IPP-1002", "000000102"), ("2027-01-15", "IPP-1003", "000000103"),
             ("2027-01-19", "IPP-1006", "000000101"), ("2027-01-21", "IPP-1007", "000000101")]
    for jour, patient, inpe in passe:
        date_du_jour(jour)
        id_c = his.ouvrir_consultation(connexion, patient, inpe, "AMBULATOIRE", "Consultation de suivi", 1)
        his.completer_consultation(connexion, id_c, "Examen sans particularité.", "Suivi", "")
        fse.emettre(connexion, fse.feuille_ouverte(connexion, id_c))
    # Un dossier oublié : il dépassera le délai de 60 jours
    date_du_jour("2026-11-10")
    his.ouvrir_consultation(connexion, "IPP-1008", "000000101", "AMBULATOIRE", "Lombalgie", 1)
    # Situation de départ : trois jours avant le transfert
    date_du_jour("2027-01-27")
    accords.demander(connexion, "IPP-1002", "000000102", 3, "2027-01-27")
    id_h = his.ouvrir_consultation(connexion, "IPP-1002", "000000102", "HOSPITALISATION", "Diabète déséquilibré", 3)
    his.completer_consultation(connexion, id_h, "Adaptation du traitement pendant le séjour.", "Diabète de type 2 déséquilibré", "Metformine 850 mg, 2 par jour")
    date_du_jour("2027-01-29")
    id_c = his.ouvrir_consultation(connexion, "IPP-1001", "000000101", "AMBULATOIRE", "Fatigue persistante", 1)
    his.demander_analyse(connexion, id_c, "TSH")
    id_p = his.ouvrir_consultation(connexion, "IPP-1003", "000000103", "AMBULATOIRE", "Palpitations", 1)
    imagerie.demander(connexion, id_p, "RXT", "Palpitations, recherche d’une anomalie du cœur")
    his.ouvrir_consultation(connexion, "IPP-1004", "000000101", "AMBULATOIRE", "Gêne respiratoire", 1)
    for ipp, inpe, debut, motif, *mode in RENDEZ_VOUS:
        rendezvous.prendre(connexion, ipp, inpe, debut, motif, *mode)
    journal.ecrire(connexion, "Système", "Données fictives chargées", "Base")


def initialiser(connexion):
    creer_tables(connexion)
    remplir(connexion)
    comptes.creer_demonstration(connexion)
