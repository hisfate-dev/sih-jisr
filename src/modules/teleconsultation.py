"""Téléconsultation : une salle privée par rendez-vous vidéo.

L'image et le son passent directement d'un navigateur à l'autre (WebRTC). Le serveur
transmet seulement la mise en relation et les messages écrits.
"""
from datetime import datetime

from modules import droits, his


def _lire(connexion, id_rdv, moi):
    r = connexion.execute("""SELECT r.*, t.consentement, t.offre, t.reponse, t.numero, t.entree, t.id_consultation, p.nom, p.prenom, p.date_naissance, p.cin,
        m.nom AS medecin FROM Teleconsultation t JOIN RendezVous r USING (id_rdv) JOIN Patient p USING (id_patient)
        JOIN Professionnel m USING (inpe) WHERE t.id_rdv=?""", (id_rdv,)).fetchone()
    if r is None:
        raise LookupError("Téléconsultation introuvable.")
    if (moi["role"] == "patient" and r["id_patient"] != moi["id_patient"]) or (moi["role"] == "medecin" and r["inpe"] != moi["inpe"]):
        raise PermissionError
    return dict(r)


def _ouverte(connexion, r):
    if r["statut"] != "Prévu":
        raise ValueError("Cette téléconsultation est terminée.")
    if r["debut"][:10] != droits.date_simulee(connexion):
        raise ValueError("La salle ouvre le jour du rendez-vous.")


def etat(connexion, id_rdv, moi):
    r = _lire(connexion, id_rdv, moi)
    messages = [dict(m) for m in connexion.execute("SELECT id_message, role, heure, texte FROM TeleMessage WHERE id_rdv=? ORDER BY id_message", (id_rdv,))]
    ouverte = r["statut"] == "Prévu" and r["debut"][:10] == droits.date_simulee(connexion)
    return {c: r[c] for c in ("id_rdv", "id_patient", "debut", "motif", "statut", "consentement", "numero", "entree", "nom", "prenom", "date_naissance",
                              "cin", "medecin")} | {"ouverte": ouverte, "messages": messages,
                                                    "offre": r["offre"] if moi["role"] == "patient" else "",
                                                    "reponse": r["reponse"] if moi["role"] == "medecin" else ""}


def entrer(connexion, id_rdv, moi, consentement):
    """Le patient donne son accord avant chaque entrée. Son arrivée demande une nouvelle mise en relation au médecin."""
    r = _lire(connexion, id_rdv, moi)
    _ouverte(connexion, r)
    if moi["role"] == "patient":
        if not consentement:
            raise ValueError("L’accord du patient est nécessaire pour une téléconsultation.")
        connexion.execute("UPDATE Teleconsultation SET consentement=1, entree=entree+1, offre='', reponse='' WHERE id_rdv=?", (id_rdv,))
    return etat(connexion, id_rdv, moi)


def signaler(connexion, id_rdv, moi, description, numero=0):
    r = _lire(connexion, id_rdv, moi)
    _ouverte(connexion, r)
    if not isinstance(description, str) or len(description) > 40_000:
        raise ValueError("Description de connexion incorrecte.")
    if moi["role"] == "medecin":
        connexion.execute("UPDATE Teleconsultation SET offre=?, reponse='', numero=numero+1 WHERE id_rdv=?", (description, id_rdv))
    elif int(numero) == r["numero"]:  # une réponse à une ancienne offre est ignorée
        connexion.execute("UPDATE Teleconsultation SET reponse=? WHERE id_rdv=?", (description, id_rdv))
    return etat(connexion, id_rdv, moi)


def ecrire(connexion, id_rdv, moi, texte):
    _ouverte(connexion, _lire(connexion, id_rdv, moi))
    if not texte.strip():
        raise ValueError("Le message est vide.")
    connexion.execute("INSERT INTO TeleMessage (id_rdv,role,heure,texte) VALUES (?,?,?,?)",
                      (id_rdv, moi["role"], datetime.now().strftime("%H:%M"), texte.strip()[:500]))
    return etat(connexion, id_rdv, moi)


def terminer(connexion, id_rdv, moi):
    """La salle ferme et la consultation s'ouvre : compte rendu, ordonnance et feuille de soins suivent le circuit normal."""
    r = _lire(connexion, id_rdv, moi)
    _ouverte(connexion, r)
    if not r["consentement"]:
        raise ValueError("Le patient n’est pas encore entré dans la salle.")
    id_c = his.ouvrir_consultation(connexion, r["id_patient"], r["inpe"], "AMBULATOIRE", f"Téléconsultation : {r['motif']}", 1)
    connexion.execute("UPDATE RendezVous SET statut='Venu' WHERE id_rdv=?", (id_rdv,))
    connexion.execute("UPDATE Teleconsultation SET offre='', reponse='', id_consultation=? WHERE id_rdv=?", (id_c, id_rdv))
    return r["id_patient"]
