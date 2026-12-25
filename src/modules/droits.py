"""Règles d'assurance : qui gère, quels droits, quel taux.

La loi 54.23 change l'organisme GESTIONNAIRE du régime public, pas le régime lui-même.
Le gestionnaire dépend donc de la date ; le taux dépend du régime.
"""
from datetime import date

TRANSFERT = "2027-02-01"
REGIMES = {"PUBLIC": "AMO secteur public", "PRIVE": "AMO secteur privé", "ETUDIANT": "AMO étudiants"}


def date_simulee(connexion):
    return connexion.execute("SELECT valeur FROM Parametre WHERE cle='date'").fetchone()[0]


def gestionnaire(regime, jour):
    if regime == "PRIVE":
        return "CNSS"
    if regime == "PUBLIC":
        return "CNSS" if jour >= TRANSFERT else "CNOPS"
    return None if jour >= TRANSFERT else "CNOPS"  # régime étudiant abrogé au transfert


def age(naissance, jour):
    n, j = date.fromisoformat(naissance), date.fromisoformat(jour)
    return j.year - n.year - ((j.month, j.day) < (n.month, n.day))


def verifier(patient, affiliation, jour):
    """Renvoie (droits ouverts ?, explication)."""
    regime, qualite = affiliation["regime"], affiliation["qualite"]
    if regime == "ETUDIANT":
        if jour >= TRANSFERT:
            return False, "Le régime étudiant est abrogé depuis le 1er février 2027. Rattacher la personne au régime d’un parent ou l’orienter vers l’AMO Tadamon."
        return True, "Droits ouverts au régime étudiant, jusqu’au 31 janvier 2027."
    if qualite == "enfant":
        ans = age(patient["date_naissance"], jour)
        limite = (30 if jour >= TRANSFERT else 26) if affiliation["certificat"] else 21
        if ans >= limite:
            suite = " La limite passe à 30 ans le 1er février 2027." if affiliation["certificat"] and jour < TRANSFERT and ans < 30 else ""
            return False, f"Enfant à charge de {ans} ans : la limite est de {limite} ans.{suite}"
        return True, f"Enfant à charge de {ans} ans, limite de {limite} ans."
    return True, f"Droits ouverts, {REGIMES[regime]}."


def taux(affiliation, type_soin):
    """Part prise en charge, pour un hôpital public (règles simplifiées)."""
    if affiliation["regime"] == "PUBLIC":
        if affiliation["ald"] or type_soin == "HOSPITALISATION":
            return 1.0
        return 0.8
    if affiliation["regime"] == "PRIVE":
        return 0.9 if affiliation["ald"] else 0.7
    return None  # régime étudiant : taux non intégré au prototype


def rattacher_etudiant(connexion, id_patient, matricule_parent):
    parent = connexion.execute(
        "SELECT regime, mutuelle FROM Affiliation WHERE matricule=? AND qualite='assuré'", (matricule_parent.strip(),)).fetchone()
    if parent is None:
        raise ValueError("Aucun assuré ne porte ce matricule.")
    connexion.execute("UPDATE Affiliation SET regime=?, matricule=?, qualite='enfant', certificat=1, mutuelle=? WHERE id_patient=?",
                      (parent["regime"], matricule_parent.strip(), parent["mutuelle"], id_patient))
