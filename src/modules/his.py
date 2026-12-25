"""HIS et LIS : patients, consultations, demandes d'analyses et résultats."""
from datetime import date
from modules import accords, droits, fse, imagerie, interop, ordonnances


def patient(connexion, id_patient):
    ligne = connexion.execute("SELECT * FROM Patient WHERE id_patient=?", (id_patient,)).fetchone()
    if ligne is None:
        raise LookupError("Patient introuvable.")
    return dict(ligne)


def affiliation(connexion, id_patient):
    return dict(connexion.execute("SELECT * FROM Affiliation WHERE id_patient=?", (id_patient,)).fetchone())


def fiche_admin(connexion, id_patient):
    """Identité et droits, sans aucune donnée médicale."""
    p, a, jour = patient(connexion, id_patient), affiliation(connexion, id_patient), droits.date_simulee(connexion)
    ouverts, detail = droits.verifier(p, a, jour)
    fiche = {c: p[c] for c in ("id_patient", "nom", "prenom", "date_naissance", "sexe", "cin", "telephone", "ville")}
    a.pop("ald")  # une affection de longue durée est une donnée de santé
    fiche.update(age=droits.age(p["date_naissance"], jour), affiliation=a, regime=droits.REGIMES[a["regime"]],
                 gestionnaire=droits.gestionnaire(a["regime"], jour), droits=ouverts, droits_detail=detail)
    return fiche


def rechercher(connexion, texte):
    motif = f"%{texte.strip()}%"
    lignes = connexion.execute("SELECT id_patient FROM Patient WHERE nom||' '||prenom||' '||nom LIKE ? OR cin LIKE ? OR id_patient LIKE ? ORDER BY nom, prenom",
                               (motif, motif, motif)).fetchall()
    return [fiche_admin(connexion, l[0]) for l in lignes]


def ajouter_patient(connexion, d):
    jour = droits.date_simulee(connexion)
    for champ in ("nom", "prenom", "date_naissance", "sexe", "regime", "matricule", "qualite"):
        if not str(d.get(champ, "")).strip():
            raise ValueError(f"Le champ « {champ.replace('_', ' ')} » est obligatoire.")
    if d["sexe"] not in ("F", "M") or d["regime"] not in droits.REGIMES or d["qualite"] not in ("assuré", "conjoint", "enfant", "étudiant"):
        raise ValueError("Sexe, régime ou qualité inconnus.")
    try:
        naissance = date.fromisoformat(d["date_naissance"])
    except ValueError:
        raise ValueError("La date de naissance est impossible.") from None
    if naissance.isoformat() > jour:
        raise ValueError("La date de naissance est dans le futur.")
    cin = d.get("cin", "").strip().upper()
    if cin and (autre := connexion.execute("SELECT id_patient FROM Patient WHERE cin=?", (cin,)).fetchone()):
        raise ValueError(f"Cette CIN existe déjà dans le dossier {autre[0]}.")
    nom, prenom = d["nom"].strip().upper(), d["prenom"].strip()
    autre = connexion.execute("SELECT id_patient FROM Patient WHERE nom=? AND lower(prenom)=lower(?) AND date_naissance=?",
                              (nom, prenom, naissance.isoformat())).fetchone()
    if autre:
        raise ValueError(f"Ce patient existe déjà : dossier {autre[0]}.")
    numero = connexion.execute("SELECT MAX(CAST(substr(id_patient,5) AS INTEGER))+1 FROM Patient").fetchone()[0]
    ipp = f"IPP-{numero}"
    connexion.execute("INSERT INTO Patient (id_patient,nom,prenom,date_naissance,sexe,cin,telephone,ville) VALUES (?,?,?,?,?,?,?,?)",
                      (ipp, nom, prenom, naissance.isoformat(), d["sexe"], cin, d.get("telephone", ""), d.get("ville", "")))
    connexion.execute("INSERT INTO Affiliation (id_patient,regime,matricule,qualite,certificat) VALUES (?,?,?,?,?)",
                      (ipp, d["regime"], d["matricule"].strip(), d["qualite"], 1 if d.get("certificat") else 0))
    return ipp


def ouvrir_consultation(connexion, id_patient, inpe, type_soin, motif, jours):
    jour, p = droits.date_simulee(connexion), patient(connexion, id_patient)
    medecin = connexion.execute("SELECT * FROM Professionnel WHERE inpe=?", (inpe,)).fetchone()
    if medecin is None:
        raise ValueError("Médecin inconnu.")
    if type_soin not in ("AMBULATOIRE", "HOSPITALISATION"):
        raise ValueError("Type de venue inconnu.")
    if not motif.strip():
        raise ValueError("Le motif est obligatoire.")
    if not 1 <= jours <= 60:
        raise ValueError("La durée doit être comprise entre 1 et 60 jours.")
    curseur = connexion.execute("INSERT INTO Consultation (id_patient,inpe,date_soin,type,motif) VALUES (?,?,?,?,?)",
                                (id_patient, inpe, jour, type_soin, motif.strip()))
    id_c = curseur.lastrowid
    c = connexion.execute("SELECT * FROM Consultation WHERE id_consultation=?", (id_c,)).fetchone()
    message = interop.hl7_admission(p, c, medecin, jour, interop.prochain_numero(connexion))
    interop.enregistrer(connexion, jour, "SIH", "Jisr Sehha", "HL7 v2", "ADT^A01", message, id_patient)
    fse.ajouter_acte(connexion, id_c, "F" if type_soin == "HOSPITALISATION" else medecin["code_acte"],
                     jours if type_soin == "HOSPITALISATION" else 1)
    if type_soin == "HOSPITALISATION":
        accords.rattacher(connexion, id_patient, id_c)
    return id_c


def completer_consultation(connexion, id_c, observation, diagnostic, prescription):
    if connexion.execute("UPDATE Consultation SET observation=?, diagnostic=?, prescription=? WHERE id_consultation=?",
                         (observation, diagnostic, prescription, id_c)).rowcount == 0:
        raise LookupError("Consultation introuvable.")


def demander_analyse(connexion, id_c, code):
    jour = droits.date_simulee(connexion)
    c = connexion.execute("SELECT id_patient FROM Consultation WHERE id_consultation=?", (id_c,)).fetchone()
    tarif = connexion.execute("SELECT * FROM Tarif WHERE code=? AND unite IS NOT NULL", (code,)).fetchone()
    if c is None or tarif is None:
        raise ValueError("Consultation ou analyse inconnue.")
    if connexion.execute("SELECT 1 FROM Analyse WHERE id_consultation=? AND code=?", (id_c, code)).fetchone():
        raise ValueError("Cette analyse est déjà demandée pour cette consultation.")
    id_a = connexion.execute("INSERT INTO Analyse (id_consultation,code) VALUES (?,?)", (id_c, code)).lastrowid
    message = interop.hl7_demande(patient(connexion, c[0]), f"ORD{int(id_a):05d}", tarif, jour, interop.prochain_numero(connexion))
    interop.enregistrer(connexion, jour, "SIH", "LIS", "HL7 v2", "ORM^O01", message, c[0])
    return c[0]


def analyses(connexion, id_consultation=None):
    filtre = "WHERE a.id_consultation=?" if id_consultation else ""
    return [dict(l) for l in connexion.execute(
        f"""SELECT a.*, t.libelle, t.unite, t.mini, t.maxi, p.id_patient, p.nom, p.prenom, p.date_naissance, p.cin, c.date_soin
            FROM Analyse a JOIN Tarif t USING (code) JOIN Consultation c USING (id_consultation)
            JOIN Patient p USING (id_patient) {filtre} ORDER BY a.statut, a.id_analyse DESC""",
        (id_consultation,) if id_consultation else ())]


def valider_resultat(connexion, id_a, valeur):
    jour = droits.date_simulee(connexion)
    a = connexion.execute("SELECT a.*, c.id_patient FROM Analyse a JOIN Consultation c USING (id_consultation) WHERE id_analyse=?", (id_a,)).fetchone()
    if a is None or a["statut"] == "Validée":
        raise ValueError("Cette analyse n’attend pas de résultat.")
    if not 0 <= valeur <= 10000:
        raise ValueError("La valeur est hors limites.")
    tarif = connexion.execute("SELECT * FROM Tarif WHERE code=?", (a["code"],)).fetchone()
    connexion.execute("UPDATE Analyse SET statut='Validée', valeur=?, date_resultat=? WHERE id_analyse=?", (valeur, jour, id_a))
    message = interop.hl7_resultat(patient(connexion, a["id_patient"]), id_a, tarif, valeur, jour, interop.prochain_numero(connexion))
    interop.enregistrer(connexion, jour, "LIS", "SIH", "HL7 v2", "ORU^R01", message, a["id_patient"])
    fse.ajouter_acte(connexion, a["id_consultation"], a["code"], 1)  # l'acte validé rejoint la feuille de soins
    return a["id_patient"]


def consultations(connexion, id_patient=None):
    filtre = "WHERE c.id_patient=?" if id_patient else ""
    lignes = connexion.execute(f"""SELECT c.*, p.nom, p.prenom, p.date_naissance, p.cin, m.nom AS medecin, m.specialite FROM Consultation c
        JOIN Patient p USING (id_patient) JOIN Professionnel m USING (inpe) {filtre}
        ORDER BY c.date_soin DESC, c.id_consultation DESC""", (id_patient,) if id_patient else ()).fetchall()
    return [dict(l) | {"analyses": analyses(connexion, l["id_consultation"]),
                       "examens": imagerie.lister(connexion, l["id_consultation"]),
                       "ordonnances": ordonnances.lister(connexion, l["id_consultation"])} for l in lignes]


def noter_allergies(connexion, id_patient, allergies, antecedents):
    patient(connexion, id_patient)
    connexion.execute("UPDATE Patient SET allergies=?, antecedents=? WHERE id_patient=?",
                      (allergies.strip()[:200], antecedents.strip()[:300], id_patient))


def dossier_medical(connexion, id_patient):
    p = patient(connexion, id_patient)
    return fiche_admin(connexion, id_patient) | {
        "allergies": p["allergies"], "antecedents": p["antecedents"],
        "ald": affiliation(connexion, id_patient)["ald"], "consultations": consultations(connexion, id_patient)}
