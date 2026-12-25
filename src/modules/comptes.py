"""Comptes, mots de passe et sessions."""
import hashlib
import hmac
import secrets
import time

ROLES = {"admission": "Admission", "medecin": "Médecin", "labo": "Laboratoire et imagerie",
         "facturation": "Facturation", "patient": "Patient", "direction": "Direction"}
TOURS = 60_000               # itérations PBKDF2
DUREE = 12 * 3600            # une session dure 12 heures
ESSAIS, ATTENTE = 5, 60      # cinq erreurs, puis une minute d'attente
MOT_DE_PASSE_DEMO = "pont-2027"
DEMONSTRATION = [
    ("admission", "Samira Kettani", "admission", "", ""),
    ("medecin", "Dr Leïla Berrada", "medecin", "000000101", ""),
    ("labo", "Rachid Benomar", "labo", "", ""),
    ("facturation", "Hicham Lahlou", "facturation", "", ""),
    ("patient", "Salma Bennani", "patient", "", "IPP-1001"),
    ("direction", "Nawal Tahiri", "direction", "", ""),
]


def _hacher(mot_de_passe, sel):
    return hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), bytes.fromhex(sel), TOURS).hex()


def _empreinte(jeton):
    return hashlib.sha256(jeton.encode()).hexdigest()


def creer_demonstration(connexion):
    sel = secrets.token_hex(16)  # un seul calcul : le mot de passe de démonstration est public
    empreinte = _hacher(MOT_DE_PASSE_DEMO, sel)
    connexion.executemany("INSERT INTO Utilisateur (identifiant,nom,role,inpe,id_patient,sel,empreinte) VALUES (?,?,?,?,?,?,?)",
                          [(*u, sel, empreinte) for u in DEMONSTRATION])


def lister(connexion):
    return [dict(l) for l in connexion.execute("SELECT identifiant,nom,role,inpe,id_patient,actif FROM Utilisateur ORDER BY role, nom")]


def creer(connexion, d):
    identifiant, nom, role = d["identifiant"].strip().lower(), d["nom"].strip(), d["role"]
    if not 3 <= len(identifiant) <= 40 or not all(c.isalnum() or c in ".-_" for c in identifiant):
        raise ValueError("L’identifiant doit avoir 3 à 40 lettres, chiffres, points ou tirets.")
    if not nom or role not in ROLES:
        raise ValueError("Le nom et le profil sont obligatoires.")
    if len(d["mot_de_passe"]) < 8:
        raise ValueError("Le mot de passe doit avoir au moins 8 caractères.")
    if connexion.execute("SELECT 1 FROM Utilisateur WHERE identifiant=?", (identifiant,)).fetchone():
        raise ValueError("Cet identifiant existe déjà.")
    id_patient, inpe = d.get("id_patient", "") if role == "patient" else "", d.get("inpe", "") if role == "medecin" else ""
    if role == "patient" and not connexion.execute("SELECT 1 FROM Patient WHERE id_patient=?", (id_patient,)).fetchone():
        raise ValueError("Choisir le dossier du patient.")
    if role == "medecin" and not connexion.execute("SELECT 1 FROM Professionnel WHERE inpe=?", (inpe,)).fetchone():
        raise ValueError("Choisir le médecin.")
    sel = secrets.token_hex(16)
    connexion.execute("INSERT INTO Utilisateur (identifiant,nom,role,inpe,id_patient,sel,empreinte) VALUES (?,?,?,?,?,?,?)",
                      (identifiant, nom, role, inpe, id_patient, sel, _hacher(d["mot_de_passe"], sel)))
    return identifiant


def activer(connexion, identifiant, actif):
    if connexion.execute("UPDATE Utilisateur SET actif=? WHERE identifiant=?", (1 if actif else 0, identifiant)).rowcount == 0:
        raise LookupError("Compte introuvable.")
    if not actif:
        connexion.execute("DELETE FROM Session WHERE identifiant=?", (identifiant,))


def ouvrir_session(connexion, identifiant, mot_de_passe):
    """Renvoie (jeton, utilisateur), ou (None, explication)."""
    maintenant, identifiant = int(time.time()), str(identifiant).strip().lower()
    u = connexion.execute("SELECT * FROM Utilisateur WHERE identifiant=?", (identifiant,)).fetchone()
    if u and u["bloque_jusqua"] > maintenant:
        return None, "Trop d’essais. Attendre une minute."
    calcul = _hacher(str(mot_de_passe), u["sel"] if u else "00" * 16)  # même durée si le compte n'existe pas
    if not u or not u["actif"] or not hmac.compare_digest(calcul, u["empreinte"]):
        if u:
            echecs = u["echecs"] + 1
            bloque = maintenant + ATTENTE if echecs >= ESSAIS else 0
            connexion.execute("UPDATE Utilisateur SET echecs=?, bloque_jusqua=? WHERE identifiant=?", (0 if bloque else echecs, bloque, identifiant))
        return None, "Identifiant ou mot de passe incorrect."
    jeton = secrets.token_urlsafe(32)
    connexion.execute("UPDATE Utilisateur SET echecs=0, bloque_jusqua=0 WHERE identifiant=?", (identifiant,))
    connexion.execute("DELETE FROM Session WHERE expire<?", (maintenant,))
    connexion.execute("INSERT INTO Session VALUES (?,?,?)", (_empreinte(jeton), identifiant, maintenant + DUREE))
    return jeton, publier(u)


def publier(u):
    return {c: u[c] for c in ("identifiant", "nom", "role", "inpe", "id_patient")}


def reconnaitre(connexion, jeton):
    if not jeton:
        return None
    u = connexion.execute("SELECT u.* FROM Session s JOIN Utilisateur u USING (identifiant) WHERE s.empreinte=? AND s.expire>? AND u.actif=1",
                          (_empreinte(jeton), int(time.time()))).fetchone()
    return publier(u) if u else None


def fermer_session(connexion, jeton):
    connexion.execute("DELETE FROM Session WHERE empreinte=?", (_empreinte(jeton),))
