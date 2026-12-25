"""Accord préalable : la caisse se prononce avant une hospitalisation.

Le soin n'est jamais bloqué : seule la feuille de soins attend l'accord.
Hypothèse : la CNSS reprend les accords déjà donnés par la CNOPS, comme ses autres obligations.
"""
from datetime import date

from modules import droits, his, interop

SEJOUR_MAX = 15  # règle simulée : au-delà, l'organisme demande de fractionner le séjour


def _jours_factures(connexion, id_c):
    return int(connexion.execute("""SELECT COALESCE(SUM(quantite),0) FROM Acte JOIN Feuille USING (id_feuille)
        WHERE id_consultation=? AND code='F'""", (id_c,)).fetchone()[0])


def pour_consultation(connexion, id_c):
    a = connexion.execute("SELECT * FROM Accord WHERE id_consultation=? AND statut='Accordé' ORDER BY id_accord DESC LIMIT 1", (id_c,)).fetchone()
    return dict(a) if a else None


def controler(connexion, consultation):
    """Contrôle de la feuille : (correct ?, explication)."""
    if consultation["type"] != "HOSPITALISATION":
        return True, "Non demandé pour une consultation."
    a = pour_consultation(connexion, consultation["id_consultation"])
    if a is None:
        return False, "Aucun accord pour cette hospitalisation. L’admission doit le demander."
    jours = _jours_factures(connexion, consultation["id_consultation"])
    if jours > a["jours"]:
        return False, f"Accord donné pour {int(a['jours'])} jour(s), séjour de {jours}."
    repris = ", repris par la CNSS" if a["destinataire"] == "CNOPS" and droits.date_simulee(connexion) >= droits.TRANSFERT else ""
    return True, f"Accord {a['numero']} de la {a['destinataire']}{repris}."


def rattacher(connexion, id_patient, id_c):
    """À l'entrée, un accord déjà obtenu rejoint l'hospitalisation."""
    a = connexion.execute("""SELECT id_accord FROM Accord WHERE id_patient=? AND statut='Accordé' AND id_consultation IS NULL
        ORDER BY id_accord LIMIT 1""", (id_patient,)).fetchone()
    if a:
        connexion.execute("UPDATE Accord SET id_consultation=? WHERE id_accord=?", (id_c, a[0]))


def _sejour_sans_accord(connexion, id_patient):
    for c in connexion.execute("SELECT * FROM Consultation WHERE id_patient=? AND type='HOSPITALISATION' ORDER BY id_consultation DESC", (id_patient,)).fetchall():
        if not controler(connexion, c)[0]:
            return c
    return None


def demander(connexion, id_patient, inpe, jours, date_prevue):
    jour = droits.date_simulee(connexion)
    p, a = his.patient(connexion, id_patient), his.affiliation(connexion, id_patient)
    if connexion.execute("SELECT 1 FROM Professionnel WHERE inpe=?", (inpe,)).fetchone() is None:
        raise ValueError("Médecin inconnu.")
    if not 1 <= jours <= 60:
        raise ValueError("La durée doit être comprise entre 1 et 60 jours.")
    sejour = _sejour_sans_accord(connexion, id_patient)
    prevue = sejour["date_soin"] if sejour else date.fromisoformat(date_prevue).isoformat()
    if not sejour and prevue < jour:
        raise ValueError("La date d’entrée est déjà passée.")
    destinataire = droits.gestionnaire(a["regime"], jour)
    if destinataire is None:
        raise ValueError("Aucun organisme ne gère ce régime à cette date.")
    rang = int(connexion.execute("SELECT COALESCE(MAX(id_accord),0)+1 FROM Accord").fetchone()[0])
    demande = interop.fhir_accord(f"ACC-{rang:04d}", p, a, inpe, jours, prevue, destinataire, jour)
    interop.enregistrer(connexion, jour, "Jisr Sehha", destinataire, "FHIR R4", "Claim (accord préalable)", demande, id_patient)
    ouverts, detail = droits.verifier(p, a, prevue)  # réponse simulée de l'organisme
    motif = detail if not ouverts else f"Séjour de plus de {SEJOUR_MAX} jours : fractionner la demande." if jours > SEJOUR_MAX else ""
    numero = "" if motif else f"AP-{jour[:4]}-{rang:04d}"
    reponse = interop.fhir_reponse(demande["entry"][2]["resource"], not motif, None, motif, jour)
    if numero:
        reponse["preAuthRef"] = numero
    interop.enregistrer(connexion, jour, destinataire, "Jisr Sehha", "FHIR R4", "ClaimResponse (accord préalable)", reponse, id_patient)
    connexion.execute("""INSERT INTO Accord (id_patient,id_consultation,inpe,jours,date_prevue,date_demande,destinataire,statut,numero,motif)
        VALUES (?,?,?,?,?,?,?,?,?,?)""", (id_patient, sejour["id_consultation"] if sejour and not motif else None, inpe, jours, prevue, jour,
                                          destinataire, "Refusé" if motif else "Accordé", numero, motif))
    return {"statut": "Refusé" if motif else "Accordé", "destinataire": destinataire, "motif": motif, "numero": numero}


def lister(connexion):
    accords = [dict(l) for l in connexion.execute("""SELECT x.*, p.nom, p.prenom, p.date_naissance, p.cin, m.nom AS medecin FROM Accord x
        JOIN Patient p USING (id_patient) JOIN Professionnel m USING (inpe) ORDER BY x.id_accord DESC""")]
    attente = []
    for c in connexion.execute("""SELECT c.*, p.nom, p.prenom, p.date_naissance, p.cin FROM Consultation c JOIN Patient p USING (id_patient)
            WHERE c.type='HOSPITALISATION' ORDER BY c.id_consultation DESC""").fetchall():
        ok, detail = controler(connexion, c)
        if not ok:
            attente.append({k: c[k] for k in ("id_consultation", "id_patient", "nom", "prenom", "date_naissance", "cin", "date_soin", "inpe")}
                           | {"detail": detail, "jours": _jours_factures(connexion, c["id_consultation"])})
    return {"accords": accords, "attente": attente}
