"""Interopérabilité : messages HL7 v2, ressources FHIR R4 et conversions (suite du TP 03)."""
import json
from modules import droits

ETABLISSEMENT = "CH_JISR"


ECHAPPEMENT = str.maketrans({"\\": "\\E\\", "|": "\\F\\", "^": "\\S\\", "&": "\\T\\", "~": "\\R\\", "\r": " ", "\n": " "})


def _propre(texte):
    """Empêche une saisie de casser la structure du message HL7."""
    return str(texte).translate(ECHAPPEMENT)


def _horodate(jour):
    return jour.replace("-", "") + "0900"


def _pid(p):
    return "|".join(["PID", "1", "", f"{_propre(p['id_patient'])}^^^{ETABLISSEMENT}^PI", "",
                     f"{_propre(p['nom'])}^{_propre(p['prenom'])}", "", p["date_naissance"].replace("-", ""), p["sexe"]])


def hl7_admission(patient, consultation, professionnel, jour, numero):
    classe = "I" if consultation["type"] == "HOSPITALISATION" else "O"
    return "\n".join([
        f"MSH|^~\\&|SIH|{ETABLISSEMENT}|JISR|{ETABLISSEMENT}|{_horodate(jour)}||ADT^A01|MSG{numero:05d}|P|2.5",
        f"EVN|A01|{_horodate(jour)}", _pid(patient),
        f"PV1|1|{classe}|||||{professionnel['inpe']}^{_propre(professionnel['nom'])}"])


def hl7_demande(patient, ordre, tarif, jour, numero, destinataire="LIS"):
    return "\n".join([
        f"MSH|^~\\&|SIH|{ETABLISSEMENT}|{destinataire}|{ETABLISSEMENT}|{_horodate(jour)}||ORM^O01|MSG{numero:05d}|P|2.5",
        _pid(patient), f"ORC|NW|{ordre}", f"OBR|1|{ordre}||{tarif['code']}^{_propre(tarif['libelle'])}"])


def hl7_resultat(patient, analyse, tarif, valeur, jour, numero):
    drapeau = "L" if valeur < tarif["mini"] else "H" if valeur > tarif["maxi"] else "N"
    return "\n".join([
        f"MSH|^~\\&|LIS|{ETABLISSEMENT}|SIH|{ETABLISSEMENT}|{_horodate(jour)}||ORU^R01|MSG{numero:05d}|P|2.5",
        _pid(patient), f"OBR|1|ORD{analyse:05d}||{tarif['code']}^{_propre(tarif['libelle'])}",
        f"OBX|1|NM|{tarif['code']}^{_propre(tarif['libelle'])}||{valeur}|{tarif['unite']}|{tarif['mini']}-{tarif['maxi']}|{drapeau}|||F"])


def fhir_patient(p, affiliation=None):
    ressource = {"resourceType": "Patient", "id": p["id_patient"],
                 "identifier": [{"type": {"text": "IPP"}, "value": p["id_patient"]}],
                 "name": [{"family": p["nom"], "given": [p["prenom"]]}],
                 "gender": "male" if p["sexe"] == "M" else "female", "birthDate": p["date_naissance"]}
    if affiliation:
        ressource["identifier"].append({"type": {"text": "Matricule AMO"}, "value": affiliation["matricule"]})
    return ressource


def fhir_facture(feuille, actes, patient, affiliation, consultation, destinataire, jour):
    """Lot envoyé à l'organisme. Le diagnostic n'y figure pas : principe de minimisation."""
    ref = "Patient/" + patient["id_patient"]
    couverture = {"resourceType": "Coverage", "id": "couv-" + patient["id_patient"], "status": "active",
                  "type": {"text": droits.REGIMES[affiliation["regime"]]}, "subscriberId": affiliation["matricule"],
                  "beneficiary": {"reference": ref}, "relationship": {"text": affiliation["qualite"]},
                  "payor": [{"display": destinataire}]}
    lignes = [{"sequence": n, "productOrService": {"coding": [{"code": a["code"]}], "text": a["libelle"]},
               "servicedDate": consultation["date_soin"], "quantity": {"value": a["quantite"]},
               "unitPrice": {"value": a["tnr"], "currency": "MAD"}, "net": {"value": a["montant"], "currency": "MAD"}}
              for n, a in enumerate(actes, 1)]
    facture = {"resourceType": "Claim", "id": feuille["id_feuille"], "status": "active", "use": "claim",
               "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/claim-type",
                                    "code": "institutional" if consultation["type"] == "HOSPITALISATION" else "professional"}]},
               "patient": {"reference": ref}, "created": jour, "insurer": {"display": destinataire},
               "provider": {"identifier": {"type": {"text": "INPE"}, "value": consultation["inpe"]}},
               "priority": {"coding": [{"code": "normal"}]},
               "insurance": [{"sequence": 1, "focal": True, "coverage": {"reference": "Coverage/" + couverture["id"]}}],
               "item": lignes, "total": {"value": round(sum(a["montant"] for a in actes), 2), "currency": "MAD"}}
    return {"resourceType": "Bundle", "type": "collection",
            "entry": [{"resource": r} for r in (fhir_patient(patient, affiliation), couverture, facture)]}


def fhir_accord(identifiant, patient, affiliation, inpe, jours, date_prevue, destinataire, jour):
    """Demande d'accord préalable : une ressource Claim dont l'usage est « preauthorization »."""
    tarif = {"code": "F", "libelle": "Journée d’hospitalisation", "quantite": jours}
    acte = tarif | {"tnr": 0, "montant": 0}
    lot = fhir_facture({"id_feuille": identifiant}, [acte], patient, affiliation, {"type": "HOSPITALISATION", "date_soin": date_prevue, "inpe": inpe}, destinataire, jour)
    demande = lot["entry"][2]["resource"]
    demande["use"] = "preauthorization"
    for ligne in demande["item"]:  # l'accord porte sur une durée, pas sur un montant
        del ligne["unitPrice"], ligne["net"]
    del demande["total"]
    return lot


def fhir_reponse(facture, accepte, montant, motif, jour):
    reponse = {"resourceType": "ClaimResponse", "id": "rep-" + facture["id"], "status": "active",
               "type": facture["type"], "use": facture["use"], "patient": facture["patient"], "created": jour,
               "insurer": facture["insurer"], "request": {"reference": "Claim/" + facture["id"]},
               "outcome": "complete" if accepte else "error"}
    if accepte and montant is not None:
        reponse["total"] = [{"category": {"coding": [{"code": "benefit"}]}, "amount": {"value": montant, "currency": "MAD"}}]
    if not accepte:
        reponse["error"] = [{"code": {"text": motif}}]
    return reponse


def hl7_vers_fhir(message):
    for ligne in message.replace("\r", "\n").splitlines():
        champs = ligne.strip().split("|")
        if champs[0] != "PID":
            continue
        if len(champs) < 9:
            raise ValueError("Segment PID incomplet : il faut au moins PID-8 (sexe).")
        nom, _, reste = champs[5].partition("^")
        d = champs[7]
        if len(d) < 8 or not d[:8].isdigit():
            raise ValueError("PID-7 doit contenir une date au format AAAAMMJJ.")
        return {"resourceType": "Patient", "id": champs[3].split("^")[0],
                "name": [{"family": nom, "given": [reste.split("^")[0]]}],
                "birthDate": f"{d[:4]}-{d[4:6]}-{d[6:8]}",
                "gender": {"M": "male", "F": "female", "O": "other"}.get(champs[8].strip(), "unknown")}
    raise ValueError("Segment PID introuvable.")


def fhir_vers_hl7(texte, jour):
    try:
        p = json.loads(texte)
        if p["resourceType"] != "Patient":
            raise ValueError("La ressource doit être de type Patient.")
        sexe = {"male": "M", "female": "F", "other": "O"}.get(p.get("gender"), "U")
        nom = p["name"][0]
        return "\n".join([f"MSH|^~\\&|JISR|{ETABLISSEMENT}|SIH|{ETABLISSEMENT}|{_horodate(jour)}||ADT^A01|{_propre(p['id'])}|P|2.5",
                          f"PID|1||{_propre(p['id'])}^^^{ETABLISSEMENT}||{_propre(nom['family'])}^{_propre(nom['given'][0])}||{p['birthDate'].replace('-', '')}|{sexe}"])
    except json.JSONDecodeError as erreur:
        raise ValueError(f"JSON invalide, ligne {erreur.lineno}.") from erreur
    except (KeyError, IndexError, TypeError, AttributeError) as erreur:
        raise ValueError("Champs attendus : id, name[0].family, name[0].given[0], birthDate, gender.") from erreur


def enregistrer(connexion, jour, emetteur, destinataire, standard, type_message, contenu, reference):
    if not isinstance(contenu, str):
        contenu = json.dumps(contenu, ensure_ascii=False, indent=2)
    connexion.execute("INSERT INTO Message (date,emetteur,destinataire,standard,type,contenu,reference) VALUES (?,?,?,?,?,?,?)",
                      (jour, emetteur, destinataire, standard, type_message, contenu, reference))


def prochain_numero(connexion):
    return connexion.execute("SELECT COALESCE(MAX(id_message),0)+1 FROM Message").fetchone()[0]
