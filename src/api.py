"""API REST : une adresse par ressource, un droit d'accès par profil.

traiter() ne connaît ni le réseau ni l'hébergeur : elle reçoit une connexion et renvoie
(code HTTP, objet JSON, jeton de session à poser, ou "" pour l'effacer, ou None).
"""
from datetime import date
import json
from urllib.parse import parse_qs, unquote, urlsplit

import database
from modules import (accords, comptes, droits, fse, his, identites, imagerie, interop, journal, ordonnances, pilotage,
                     rendezvous, teleconsultation)

TOUS = set(comptes.ROLES)
ACCES = {  # (ressource, méthode) : profils autorisés. Toute autre combinaison est refusée.
    ("etat", "GET"): TOUS, ("date", "POST"): TOUS, ("reinitialiser", "POST"): TOUS,
    ("patients", "GET"): {"admission", "medecin"}, ("patients", "POST"): {"admission"},
    ("dossiers", "GET"): {"medecin"}, ("dossiers", "PUT"): {"medecin"},
    ("consultations", "GET"): {"medecin"}, ("consultations", "POST"): {"admission"}, ("consultations", "PUT"): {"medecin"},
    ("analyses", "GET"): {"medecin", "labo"}, ("analyses", "POST"): {"medecin"}, ("resultats", "POST"): {"labo"},
    ("examens", "GET"): {"medecin", "labo"}, ("examens", "POST"): {"medecin"}, ("examens", "PUT"): {"labo"},
    ("ordonnances", "POST"): {"medecin"},
    ("accords", "GET"): {"admission"}, ("accords", "POST"): {"admission"},
    ("salles", "GET"): {"medecin", "patient"}, ("salles", "POST"): {"medecin", "patient"},
    ("feuilles", "GET"): {"facturation"}, ("feuilles", "POST"): {"facturation"},
    ("messages", "GET"): {"facturation"}, ("convertir", "POST"): {"facturation"},
    ("identites", "GET"): {"admission"}, ("identites", "POST"): {"admission"},
    ("rendezvous", "GET"): {"admission", "medecin"}, ("rendezvous", "POST"): {"admission"}, ("creneaux", "GET"): {"admission", "patient"},
    ("pilotage", "GET"): {"direction"}, ("journal", "GET"): {"direction"},
    ("comptes", "GET"): {"direction"}, ("comptes", "POST"): {"direction"},
    ("mon-espace", "GET"): {"patient"}, ("mes-rendezvous", "POST"): {"patient"},
}


def _etat(cx, moi):
    jour = droits.date_simulee(cx)
    return {"moi": moi, "date": jour, "transfert": droits.TRANSFERT, "gestionnaire_public": droits.gestionnaire("PUBLIC", jour),
            "jours": (date.fromisoformat(droits.TRANSFERT) - date.fromisoformat(jour)).days,
            "medecins": [dict(l) for l in cx.execute("SELECT * FROM Professionnel")],
            "analyses": [dict(l) for l in cx.execute("SELECT code, libelle FROM Tarif WHERE unite IS NOT NULL")],
            "examens": [dict(l) | {"modalite": imagerie.EXAMENS[l["code"]][0]} for l in cx.execute("SELECT code, libelle FROM Tarif") if l["code"] in imagerie.EXAMENS],
            "medicaments": [{"code": c, "nom": m[0]} for c, m in ordonnances.MEDICAMENTS.items()]}


def _router(cx, methode, ressource, cible, action, requete, d, moi):
    role, lire = moi["role"], methode == "GET"

    def noter(texte, objet):
        journal.ecrire(cx, f"{comptes.ROLES[role]}, {moi['nom']}", texte, objet)

    if ressource == "etat":
        return _etat(cx, moi)
    if ressource == "date":
        jour = date.fromisoformat(d["date"]).isoformat()
        if not "2027-01-16" <= jour <= "2027-02-28":
            raise ValueError("La date simulée va du 16 janvier au 28 février 2027.")
        cx.execute("UPDATE Parametre SET valeur=? WHERE cle='date'", (jour,))
        return _etat(cx, moi)
    if ressource == "reinitialiser":
        database.vider(cx)
        database.remplir(cx)
        return _etat(cx, moi)

    if ressource == "patients":
        if lire and cible:
            noter("Consultation de la fiche administrative", cible)
            return his.fiche_admin(cx, cible)
        if lire:
            return his.rechercher(cx, requete.get("q", ""))
        if action == "rattacher":
            droits.rattacher_etudiant(cx, cible, d["matricule"])
            noter("Rattachement au régime d’un parent", cible)
            return his.fiche_admin(cx, cible)
        ipp = his.ajouter_patient(cx, d)
        noter("Création du dossier", ipp)
        return his.fiche_admin(cx, ipp)

    if ressource == "dossiers" and cible:
        if not lire:
            his.noter_allergies(cx, cible, d["allergies"], d["antecedents"])
            noter("Allergies et antécédents mis à jour", cible)
            return his.dossier_medical(cx, cible)
        noter("Consultation du dossier médical", cible)
        return his.dossier_medical(cx, cible)

    if ressource == "consultations":
        if lire:
            return his.consultations(cx)
        if methode == "POST":
            id_c = his.ouvrir_consultation(cx, d["id_patient"], d["inpe"], d["type"], d["motif"], int(d.get("jours") or 1))
            noter("Admission enregistrée", d["id_patient"])
            return {"id_consultation": id_c}
        his.completer_consultation(cx, int(cible), d["observation"], d["diagnostic"], d["prescription"])
        ipp = cx.execute("SELECT id_patient FROM Consultation WHERE id_consultation=?", (int(cible),)).fetchone()[0]
        noter("Compte rendu enregistré", ipp)
        return his.dossier_medical(cx, ipp)

    if ressource == "analyses":
        if lire:
            return his.analyses(cx)
        ipp = his.demander_analyse(cx, int(d["id_consultation"]), d["code"])
        noter("Demande d’analyse", ipp)
        return his.dossier_medical(cx, ipp)
    if ressource == "resultats":
        noter("Résultat validé", his.valider_resultat(cx, int(cible), float(str(d["valeur"]).replace(",", "."))))
        return his.analyses(cx)

    if ressource == "examens":
        if lire and cible:
            examen = imagerie.image(cx, int(cible))
            noter("Consultation d’une image", examen["id_patient"])
            return examen
        if methode == "POST":
            ipp = imagerie.demander(cx, int(d["id_consultation"]), d["code"], d["indication"])
            noter("Demande d’imagerie", ipp)
            return his.dossier_medical(cx, ipp)
        if methode == "PUT":
            if action == "images":
                noter("Images reçues dans le PACS", imagerie.acquerir(cx, int(cible)))
            else:
                noter("Compte rendu d’imagerie", imagerie.conclure(cx, int(cible), d["compte_rendu"]))
        return imagerie.lister(cx)
    if ressource == "ordonnances":
        id_c = int(d["id_consultation"])
        if cible == "verifier":
            return ordonnances.controler(cx, id_c, d["lignes"])
        ipp, id_o = ordonnances.prescrire(cx, id_c, d["lignes"], d.get("justification", ""))
        noter("Ordonnance signée", ipp)
        return {"id_ordonnance": id_o}
    if ressource == "accords":
        if lire:
            return accords.lister(cx)
        r = accords.demander(cx, d["id_patient"], d["inpe"], int(d["jours"]), d["date_prevue"])
        noter(f"Accord préalable, {r['destinataire']} : {r['statut'].lower()}", d["id_patient"])
        return r
    if ressource == "salles" and cible:
        id_rdv = int(cible)
        if lire:
            return teleconsultation.etat(cx, id_rdv, moi)
        if action == "entrer":
            salle = teleconsultation.entrer(cx, id_rdv, moi, bool(d.get("consentement")))
            noter("Entrée en téléconsultation", salle["id_patient"])
            return salle
        if action == "signal":
            return teleconsultation.signaler(cx, id_rdv, moi, d["description"], d.get("numero", 0))
        if action == "message":
            return teleconsultation.ecrire(cx, id_rdv, moi, d["texte"])
        if action == "terminer" and role == "medecin":
            ipp = teleconsultation.terminer(cx, id_rdv, moi)
            noter("Téléconsultation terminée", ipp)
            return {"id_patient": ipp}

    if ressource == "feuilles":
        if lire:
            return fse.detail(cx, cible) if cible else fse.lister(cx)
        if cible == "toutes":
            bilan = fse.emettre_pretes(cx)
            noter(f"Envoi groupé : {bilan['envoyees']} feuille(s)", "Feuilles")
            return bilan
        f = fse.emettre(cx, cible, bool(d.get("sans_passerelle")))
        noter(f"Feuille envoyée à la {f['destinataire']} : {f['statut'].lower()}", f["id_patient"])
        return f
    if ressource == "messages":
        return [dict(l) for l in cx.execute("SELECT * FROM Message ORDER BY id_message DESC LIMIT 100")]
    if ressource == "convertir":
        if d["sens"] == "hl7":
            return {"resultat": json.dumps(interop.hl7_vers_fhir(d["texte"]), ensure_ascii=False, indent=2)}
        return {"resultat": interop.fhir_vers_hl7(d["texte"], droits.date_simulee(cx))}

    if ressource == "identites":
        if not lire:
            noter(f"Identité CNSS : {d['decision'].lower()}", identites.decider(cx, int(cible), d["decision"]))
        return identites.proposer(cx)

    if ressource == "creneaux":
        return rendezvous.libres(cx, requete["inpe"], date.fromisoformat(requete["jour"]).isoformat())
    if ressource == "rendezvous":
        if lire:
            return rendezvous.lister(cx, inpe=moi["inpe"] if role == "medecin" else None)
        if action == "accueillir":
            noter("Patient accueilli", rendezvous.accueillir(cx, int(cible)))
        elif action == "annuler":
            noter("Rendez-vous annulé", rendezvous.annuler(cx, int(cible)))
        else:
            rendezvous.prendre(cx, d["id_patient"], d["inpe"], d["debut"], d["motif"], d.get("mode", "cabinet"))
            noter("Rendez-vous pris", d["id_patient"])
        return rendezvous.lister(cx)
    if ressource == "mes-rendezvous":
        if action == "annuler":
            rendezvous.annuler(cx, int(cible), moi["id_patient"])
        else:
            rendezvous.prendre(cx, moi["id_patient"], d["inpe"], d["debut"], d["motif"], d.get("mode", "cabinet"))
        noter("Rendez-vous annulé" if action else "Rendez-vous pris en ligne", moi["id_patient"])
        return rendezvous.lister(cx, moi["id_patient"])

    if ressource == "pilotage":
        return pilotage.indicateurs(cx) | {"preparation": pilotage.preparation(cx)}
    if ressource == "journal":
        return {"lignes": journal.lire(cx), "alteree": journal.verifier(cx)}
    if ressource == "comptes":
        if not lire:
            if action:
                if cible == moi["identifiant"]:
                    raise ValueError("Impossible de fermer son propre compte.")
                comptes.activer(cx, cible, action == "ouvrir")
            noter({"ouvrir": "Compte rouvert", "fermer": "Compte fermé"}.get(action, "Compte créé"), cible if action else comptes.creer(cx, d))
        return comptes.lister(cx)
    if ressource == "mon-espace":
        ipp = moi["id_patient"]
        return his.dossier_medical(cx, ipp) | {"feuilles": fse.lister(cx, ipp), "acces": journal.lire(cx, ipp),
                                               "rendezvous": rendezvous.lister(cx, ipp)}
    raise LookupError("Adresse inconnue.")


def traiter(cx, methode, adresse, corps="", jeton=""):
    url = urlsplit(adresse)
    morceaux = [unquote(m) for m in url.path.strip("/").split("/")][1:] + ["", "", ""]
    ressource, cible, action = morceaux[:3]
    requete = {k: v[0] for k, v in parse_qs(url.query).items()}
    try:
        d = json.loads(corps) if corps else {}
        if not isinstance(d, dict):
            raise ValueError("Le corps de la requête doit être un objet JSON.")
        if ressource == "session" and methode == "POST":
            nouveau, resultat = comptes.ouvrir_session(cx, d["identifiant"], d["mot_de_passe"])
            if nouveau is None:
                return 401, {"erreur": resultat}, None
            journal.ecrire(cx, f"{comptes.ROLES[resultat['role']]}, {resultat['nom']}", "Connexion", "Session")
            return 200, _etat(cx, resultat), nouveau
        moi = comptes.reconnaitre(cx, jeton)
        if moi is None:
            return 401, {"erreur": "Se connecter pour continuer."}, ""
        if ressource == "session" and methode == "DELETE":
            comptes.fermer_session(cx, jeton)
            return 200, {"ok": True}, ""
        if (ressource, methode) not in ACCES:
            return 404, {"erreur": "Adresse inconnue."}, None
        if moi["role"] not in ACCES[ressource, methode]:
            return 403, {"erreur": "Accès refusé pour ce profil."}, None
        return 200, _router(cx, methode, ressource, cible, action, requete, d, moi), None
    except PermissionError:
        return 403, {"erreur": "Accès refusé pour ce profil."}, None
    except KeyError as erreur:
        return 400, {"erreur": f"Champ manquant : {erreur.args[0]}."}, None
    except LookupError as erreur:
        return 404, {"erreur": str(erreur)}, None
    except (ValueError, TypeError, AttributeError) as erreur:
        return 400, {"erreur": str(erreur) if isinstance(erreur, ValueError) else "Une valeur envoyée n’a pas le bon format."}, None
