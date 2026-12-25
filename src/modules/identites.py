"""Rapprochement d'identités entre le SIH et un fichier CNSS fictif."""
from difflib import SequenceMatcher
import unicodedata


def normaliser(texte):
    texte = unicodedata.normalize("NFD", texte.upper())
    mots = "".join(x if x.isalpha() else " " for x in texte if not unicodedata.combining(x)).split()
    return "".join(m for m in mots if m not in ("EL", "AL", "BEN"))


def score(p, c):
    """CIN : 50 points, date de naissance : 25, nom et prénom : 25."""
    points = 50 if p["cin"] and p["cin"] == c["cin"] else 0
    points += 25 if p["date_naissance"] == c["date_naissance"] else 0
    ressemblance = SequenceMatcher(None, normaliser(p["nom"] + " " + p["prenom"]), normaliser(c["nom"] + " " + c["prenom"])).ratio()
    return points + round(25 * ressemblance)


def proposer(connexion):
    patients = [dict(l) for l in connexion.execute("SELECT * FROM Patient")]
    resultat = []
    for ligne in connexion.execute("SELECT * FROM IdentiteCnss ORDER BY id"):
        c = dict(ligne)
        candidat = max(patients, key=lambda p: score(p, c))
        points = score(candidat, c)
        avis = "Concordance forte" if points >= 90 else "À vérifier" if points >= 45 else "Homonyme probable"
        resultat.append({"id": c["id"], "cnss": c, "score": points, "avis": avis, "decision": c["decision"],
                         "sih": {k: candidat[k] for k in ("id_patient", "nom", "prenom", "date_naissance", "cin")}})
    return resultat


def decider(connexion, identifiant, decision):
    if decision not in ("Rapproché", "Distinct"):
        raise ValueError("Décision inconnue.")
    proposition = next((x for x in proposer(connexion) if x["id"] == identifiant), None)
    if proposition is None:
        raise LookupError("Identité introuvable.")
    connexion.execute("UPDATE IdentiteCnss SET decision=? WHERE id=?", (decision, identifiant))
    connexion.execute("UPDATE Affiliation SET matricule_cnss=? WHERE id_patient=?",
                      (proposition["cnss"]["matricule"] if decision == "Rapproché" else "", proposition["sih"]["id_patient"]))
    return proposition["sih"]["id_patient"]
