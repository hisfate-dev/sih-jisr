"""Feuille de soins électronique : calcul, contrôles, envoi et réponse simulée de l'organisme."""
from datetime import date
from modules import accords, droits, interop

DELAI_JOURS = 60


def feuille_ouverte(connexion, id_c):
    ligne = connexion.execute("SELECT id_feuille FROM Feuille WHERE id_consultation=? AND statut='À envoyer'", (id_c,)).fetchone()
    return ligne[0] if ligne else None


def ajouter_acte(connexion, id_c, code, quantite):
    id_f = feuille_ouverte(connexion, id_c)
    if id_f is None:  # la précédente est partie : on ouvre une feuille complémentaire
        numero = connexion.execute("SELECT COUNT(*)+1 FROM Feuille").fetchone()[0]
        id_f = f"FSE-{numero:04d}"
        connexion.execute("INSERT INTO Feuille (id_feuille,id_consultation) VALUES (?,?)", (id_f, id_c))
    tnr = connexion.execute("SELECT tnr FROM Tarif WHERE code=?", (code,)).fetchone()[0]
    connexion.execute("INSERT INTO Acte (id_feuille,code,quantite,montant) VALUES (?,?,?,?)", (id_f, code, quantite, round(tnr * quantite, 2)))


def _contexte(connexion, id_f):
    f = connexion.execute("SELECT * FROM Feuille WHERE id_feuille=?", (id_f,)).fetchone()
    if f is None:
        raise LookupError("Feuille introuvable.")
    c = connexion.execute("SELECT * FROM Consultation WHERE id_consultation=?", (f["id_consultation"],)).fetchone()
    p = connexion.execute("SELECT * FROM Patient WHERE id_patient=?", (c["id_patient"],)).fetchone()
    a = connexion.execute("SELECT * FROM Affiliation WHERE id_patient=?", (c["id_patient"],)).fetchone()
    actes = connexion.execute("SELECT x.*, t.libelle, t.tnr FROM Acte x JOIN Tarif t USING (code) WHERE id_feuille=?", (id_f,)).fetchall()
    return dict(f), dict(c), dict(p), dict(a), [dict(x) for x in actes]


def calculer(affiliation, consultation, actes):
    total = round(sum(a["montant"] for a in actes), 2)
    part = droits.taux(affiliation, consultation["type"])
    amo = round(total * (part or 0), 2)
    return {"total": total, "taux": part, "amo": amo, "reste": round(total - amo, 2)}


def _deja_envoye(connexion, id_f, c, actes):
    for acte in actes:
        if connexion.execute("""SELECT 1 FROM Acte x JOIN Feuille f USING (id_feuille) JOIN Consultation c USING (id_consultation)
                WHERE f.statut='Acceptée' AND f.id_feuille<>? AND c.id_patient=? AND c.date_soin=? AND c.inpe=? AND x.code=?""",
                             (id_f, c["id_patient"], c["date_soin"], c["inpe"], acte["code"])).fetchone():
            return acte["libelle"]
    return None


def controler(connexion, id_f):
    """Sept contrôles faits avant l'envoi, pour éviter un rejet."""
    jour = droits.date_simulee(connexion)
    f, c, p, a, actes = _contexte(connexion, id_f)
    ouverts, detail = droits.verifier(p, a, c["date_soin"])
    ecart = (date.fromisoformat(jour) - date.fromisoformat(c["date_soin"])).days
    double = _deja_envoye(connexion, id_f, c, actes)
    dest = droits.gestionnaire(a["regime"], jour)
    part = droits.taux(a, c["type"])
    accorde, accord = accords.controler(connexion, c)
    return [
        {"nom": "Droits à la date des soins", "ok": ouverts, "detail": detail},
        {"nom": "Organisme gestionnaire", "ok": dest is not None, "detail": f"La {dest} gère ce régime à la date d’envoi." if dest else "Aucun gestionnaire pour ce régime."},
        {"nom": "Taux du régime", "ok": part is not None, "detail": f"Prise en charge de {part:.0%} pour ce soin.".replace("%", " %") if part else "Taux non intégré au prototype pour ce régime."},
        {"nom": "Accord préalable", "ok": accorde, "detail": accord},
        {"nom": "Identifiant du médecin", "ok": len(c["inpe"]) == 9 and c["inpe"].isdigit(), "detail": f"INPE {c['inpe']}."},
        {"nom": "Délai de dépôt", "ok": 0 <= ecart <= DELAI_JOURS, "detail": "La date d’envoi précède les soins." if ecart < 0 else f"{ecart} jour{'s' if ecart > 1 else ''} depuis les soins, limite de {DELAI_JOURS} jours."},
        {"nom": "Absence de doublon", "ok": double is None, "detail": f"Déjà facturé : {double}." if double else "Aucun acte identique déjà réglé."},
    ]


def organisme_repond(connexion, lot, id_f):
    """Simulateur : CNOPS ou CNSS examine le lot FHIR reçu et répond."""
    jour = droits.date_simulee(connexion)
    f, c, p, a, actes = _contexte(connexion, id_f)
    facture = lot["entry"][2]["resource"]
    recu_par, attendu = facture["insurer"]["display"], droits.gestionnaire(a["regime"], jour)
    if recu_par != attendu:
        suite = f" Le gestionnaire est désormais la {attendu}." if attendu else " Ce régime est abrogé."
        return interop.fhir_reponse(facture, False, 0, f"La {recu_par} n’est pas compétente à cette date.{suite}", jour)
    for controle in controler(connexion, id_f):
        if not controle["ok"]:
            return interop.fhir_reponse(facture, False, 0, controle["detail"], jour)
    return interop.fhir_reponse(facture, True, calculer(a, c, actes)["amo"], "", jour)


def emettre(connexion, id_f, sans_passerelle=False):
    jour = droits.date_simulee(connexion)
    f, c, p, a, actes = _contexte(connexion, id_f)
    if f["statut"] == "Acceptée":
        raise ValueError("Cette feuille est déjà acceptée.")
    if sans_passerelle:  # ancien circuit : le régime public part toujours à la CNOPS
        destinataire = "CNSS" if a["regime"] == "PRIVE" else "CNOPS"
    else:
        echecs = [x for x in controler(connexion, id_f) if not x["ok"]]
        if echecs:
            raise ValueError("Envoi retenu par Jisr Sehha. " + " ".join(x["detail"] for x in echecs))
        destinataire = droits.gestionnaire(a["regime"], jour)
    lot = interop.fhir_facture(f, actes, p, a, c, destinataire, jour)
    interop.enregistrer(connexion, jour, "SIH" if sans_passerelle else "Jisr Sehha", destinataire, "FHIR R4", "Claim", lot, id_f)
    reponse = organisme_repond(connexion, lot, id_f)
    interop.enregistrer(connexion, jour, destinataire, "SIH" if sans_passerelle else "Jisr Sehha", "FHIR R4", "ClaimResponse", reponse, id_f)
    accepte = reponse["outcome"] == "complete"
    connexion.execute("UPDATE Feuille SET statut=?, destinataire=?, date_envoi=?, montant_amo=?, motif_rejet=? WHERE id_feuille=?",
                      ("Acceptée" if accepte else "Rejetée", destinataire, jour,
                       reponse["total"][0]["amount"]["value"] if accepte else None,
                       None if accepte else reponse["error"][0]["code"]["text"], id_f))
    return detail(connexion, id_f)


def detail(connexion, id_f):
    f, c, p, a, actes = _contexte(connexion, id_f)
    jour = droits.date_simulee(connexion)
    acceptee = f["statut"] == "Acceptée"
    return f | calculer(a, c, actes) | {
        "id_patient": p["id_patient"], "nom": p["nom"], "prenom": p["prenom"], "date_naissance": p["date_naissance"], "cin": p["cin"], "patient": f"{p['prenom']} {p['nom']}", "date_soin": c["date_soin"], "type": c["type"],
        "inpe": c["inpe"], "regime": droits.REGIMES[a["regime"]], "mutuelle": a["mutuelle"], "actes": actes,
        "gestionnaire": f["destinataire"] if acceptee else droits.gestionnaire(a["regime"], jour),
        "controles": [] if acceptee else controler(connexion, id_f)}


def lister(connexion, id_patient=None):
    filtre = "WHERE c.id_patient=?" if id_patient else ""
    ids = connexion.execute(f"SELECT id_feuille FROM Feuille JOIN Consultation c USING (id_consultation) {filtre} ORDER BY id_feuille DESC",
                            (id_patient,) if id_patient else ()).fetchall()
    return [detail(connexion, i[0]) for i in ids]


def emettre_pretes(connexion):
    """Envoie en une fois toutes les feuilles qui passent les sept contrôles."""
    envoyees, montant = 0, 0
    for ligne in connexion.execute("SELECT id_feuille FROM Feuille WHERE statut<>'Acceptée' ORDER BY id_feuille").fetchall():
        id_f = ligne[0]
        if all(c["ok"] for c in controler(connexion, id_f)):
            f = emettre(connexion, id_f)
            envoyees, montant = envoyees + 1, montant + (f["montant_amo"] or 0)
    return {"envoyees": envoyees, "montant": round(montant, 2)}
