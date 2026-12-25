"""Indicateurs calculés à partir des feuilles de soins."""
from modules import droits, fse, identites


def indicateurs(connexion):
    feuilles = fse.lister(connexion)
    organismes = []
    for nom in ("CNOPS", "CNSS"):
        reglees = [f for f in feuilles if f["statut"] == "Acceptée" and f["destinataire"] == nom]
        organismes.append({"nom": nom, "nombre": len(reglees), "montant": round(sum(f["montant_amo"] for f in reglees), 2)})
    attente = [f for f in feuilles if f["statut"] == "À envoyer"]
    motifs = {}
    for f in attente:
        for c in f["controles"]:
            if not c["ok"]:
                motifs[c["nom"]] = motifs.get(c["nom"], 0) + 1
    bloquees = [f for f in attente if any(not c["ok"] for c in f["controles"])]
    identites = connexion.execute("SELECT COUNT(*), SUM(decision<>'') FROM IdentiteCnss").fetchone()
    return {"date": droits.date_simulee(connexion), "organismes": organismes, "attente": len(attente), "bloquees": len(bloquees),
            "rejetees": sum(f["statut"] == "Rejetée" for f in feuilles), "acceptees": sum(f["statut"] == "Acceptée" for f in feuilles),
            "montant_attente": round(sum(f["amo"] for f in attente), 2), "motifs": motifs,
            "identites": {"total": identites[0], "traitees": identites[1] or 0}}


def preparation(connexion):
    """Ce qu'il reste à régler avant le transfert, patient par patient."""
    taches = []
    for l in connexion.execute("SELECT * FROM Patient p JOIN Affiliation a USING (id_patient) ORDER BY nom, prenom").fetchall():
        l = dict(l)
        nom = f"{l['prenom']} {l['nom']}"
        apres, _ = droits.verifier(l, l, droits.TRANSFERT)
        avant, _ = droits.verifier(l, l, "2027-01-31")
        if avant and not apres:
            taches.append({"type": "Droits à rétablir", "patient": nom, "id_patient": l["id_patient"], "detail": "Le régime étudiant disparaît le 1er février 2027. Rattacher à un parent."})
        elif apres and not avant:
            taches.append({"type": "Droits qui s’ouvrent", "patient": nom, "id_patient": l["id_patient"], "detail": "La limite d’âge passe à 30 ans avec certificat de scolarité."})
    for i in identites.proposer(connexion):
        if not i["decision"]:
            taches.append({"type": "Identité à confirmer", "patient": f"{i['sih']['prenom']} {i['sih']['nom']}", "id_patient": i["sih"]["id_patient"], "detail": f"{i['avis']}, score {i['score']} sur 100."})
    public = connexion.execute("SELECT COUNT(*) FROM Affiliation WHERE regime='PUBLIC'").fetchone()[0]
    return {"changent_de_gestionnaire": public, "patients": connexion.execute("SELECT COUNT(*) FROM Patient").fetchone()[0], "taches": taches}
