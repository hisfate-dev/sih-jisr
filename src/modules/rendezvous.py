"""Agenda : créneaux de 30 minutes, du lundi au vendredi."""
from datetime import date, datetime
from modules import droits, his

CRENEAUX = [f"{h:02d}:{m:02d}" for h in range(8, 16) for m in (0, 30) if (h, m) >= (8, 30) and h != 12 and (h, m) != (13, 0)]


def _jour_ouvre(jour):
    return date.fromisoformat(jour).weekday() < 5


def libres(connexion, inpe, jour):
    if not _jour_ouvre(jour):
        return []
    pris = {l[0][11:] for l in connexion.execute(
        "SELECT debut FROM RendezVous WHERE inpe=? AND debut LIKE ? AND statut<>'Annulé'", (inpe, jour + "%"))}
    return [c for c in CRENEAUX if c not in pris]


def prendre(connexion, id_patient, inpe, debut, motif, mode="cabinet"):
    his.patient(connexion, id_patient)
    if connexion.execute("SELECT 1 FROM Professionnel WHERE inpe=?", (inpe,)).fetchone() is None:
        raise ValueError("Médecin inconnu.")
    if not motif.strip():
        raise ValueError("Le motif est obligatoire.")
    try:
        debut = datetime.fromisoformat(debut).strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        raise ValueError("La date du rendez-vous est impossible.") from None
    jour, heure = debut.split("T")
    if jour < droits.date_simulee(connexion):
        raise ValueError("Ce jour est déjà passé.")
    if heure not in libres(connexion, inpe, jour):
        raise ValueError("Ce créneau n’est pas disponible. Choisir une autre heure.")
    if mode not in ("cabinet", "video"):
        raise ValueError("Type de rendez-vous inconnu.")
    id_rdv = connexion.execute("INSERT INTO RendezVous (id_patient,inpe,debut,motif) VALUES (?,?,?,?)",
                               (id_patient, inpe, debut, motif.strip()[:200])).lastrowid
    if mode == "video":
        connexion.execute("INSERT INTO Teleconsultation (id_rdv) VALUES (?)", (id_rdv,))
    return id_rdv


def lister(connexion, id_patient=None, inpe=None):
    filtres, valeurs = [], []
    if id_patient:
        filtres.append("r.id_patient=?"); valeurs.append(id_patient)
    if inpe:
        filtres.append("r.inpe=?"); valeurs.append(inpe)
    ou = "WHERE " + " AND ".join(filtres) if filtres else ""
    return [dict(l) for l in connexion.execute(
        f"""SELECT r.*, p.nom, p.prenom, p.date_naissance, p.cin, m.nom AS medecin, m.specialite, t.id_rdv IS NOT NULL AS video FROM RendezVous r
            LEFT JOIN Teleconsultation t ON t.id_rdv=r.id_rdv
            JOIN Patient p USING (id_patient) JOIN Professionnel m USING (inpe) {ou} ORDER BY r.debut""", valeurs)]


def _lire(connexion, id_rdv):
    r = connexion.execute("SELECT * FROM RendezVous WHERE id_rdv=?", (id_rdv,)).fetchone()
    if r is None:
        raise LookupError("Rendez-vous introuvable.")
    if r["statut"] != "Prévu":
        raise ValueError("Ce rendez-vous est déjà clos.")
    return dict(r)


def annuler(connexion, id_rdv, id_patient=None):
    r = _lire(connexion, id_rdv)
    if id_patient and r["id_patient"] != id_patient:
        raise PermissionError
    connexion.execute("UPDATE RendezVous SET statut='Annulé' WHERE id_rdv=?", (id_rdv,))
    return r["id_patient"]


def accueillir(connexion, id_rdv):
    """Le patient est là : le rendez-vous devient une admission."""
    r = _lire(connexion, id_rdv)
    if r["debut"][:10] != droits.date_simulee(connexion):
        raise ValueError("Ce rendez-vous n’est pas prévu aujourd’hui.")
    if connexion.execute("SELECT 1 FROM Teleconsultation WHERE id_rdv=?", (id_rdv,)).fetchone():
        raise ValueError("Ce rendez-vous se tient en vidéo.")
    connexion.execute("UPDATE RendezVous SET statut='Venu' WHERE id_rdv=?", (id_rdv,))
    his.ouvrir_consultation(connexion, r["id_patient"], r["inpe"], "AMBULATOIRE", r["motif"], 1)
    return r["id_patient"]
