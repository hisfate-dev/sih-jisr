"""Journal d'accès chaîné : modifier une ligne casse toutes les empreintes suivantes."""
from datetime import datetime
import hashlib


def _empreinte(precedente, *champs):
    return hashlib.sha256("\x1f".join((precedente, *champs)).encode()).hexdigest()


def ecrire(connexion, role, action, objet):
    derniere = connexion.execute("SELECT empreinte FROM Journal ORDER BY id DESC LIMIT 1").fetchone()
    precedente = derniere[0] if derniere else "0" * 64
    instant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    connexion.execute("INSERT INTO Journal (horodatage,role,action,objet,precedente,empreinte) VALUES (?,?,?,?,?,?)",
                      (instant, role, action, objet, precedente, _empreinte(precedente, instant, role, action, objet)))


def verifier(connexion):
    """Renvoie le numéro de la première ligne altérée, ou None."""
    precedente = "0" * 64
    for l in connexion.execute("SELECT * FROM Journal ORDER BY id"):
        if l["precedente"] != precedente or l["empreinte"] != _empreinte(precedente, l["horodatage"], l["role"], l["action"], l["objet"]):
            return l["id"]
        precedente = l["empreinte"]
    return None


def lire(connexion, objet=None):
    filtre, valeurs = ("WHERE objet=?", (objet,)) if objet else ("", ())
    return [dict(l) for l in connexion.execute(f"SELECT * FROM Journal {filtre} ORDER BY id DESC LIMIT 200", valeurs)]
