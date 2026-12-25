"""PACS : demandes d'imagerie, fichiers DICOM et comptes rendus.

Les images sont des dessins calculés, jamais de vrais clichés. Le fichier produit est
un vrai fichier DICOM (partie 10, Explicit VR Little Endian), lisible par tout logiciel d'imagerie.
"""
import base64
import hashlib
from itertools import accumulate
import random
import struct

from modules import droits, fse, his, interop

EXAMENS = {  # code du tarif : (modalité DICOM, région, fenêtre centre, fenêtre largeur)
    "RXT": ("CR", "CHEST", 2000, 3600),
    "SCT": ("CT", "ABDOMEN", 1500, 2200),
    "IRM": ("MR", "HEAD", 1500, 2600),
}
COTE = 256
RACINE_UID = "2.25."  # racine libre pour des identifiants dérivés d'un nombre de 128 bits
CLASSES = {"CR": "1.2.840.10008.5.1.4.1.1.1", "CT": "1.2.840.10008.5.1.4.1.1.2", "MR": "1.2.840.10008.5.1.4.1.1.4"}


def _uid(*morceaux):
    empreinte = hashlib.sha256("/".join(map(str, morceaux)).encode()).digest()
    return RACINE_UID + str(int.from_bytes(empreinte[:16], "big"))


# ---------- Dessin ----------
def _formes(code):
    """Ellipses superposées : (centre x, centre y, demi-largeur, demi-hauteur, valeur ajoutée)."""
    if code == "RXT":
        formes = [(128, 150, 112, 130, 900), (128, 60, 34, 60, 500), (128, 150, 13, 130, 700),
                  (82, 130, 40, 76, -900), (174, 130, 40, 76, -900), (143, 165, 40, 42, 900), (128, 250, 110, 44, 700)]
        for i in range(8):  # côtes : un anneau est une ellipse moins une ellipse plus petite
            for x in (80, 176):
                formes += [(x, 72 + i * 19, 50, 15, 260), (x, 75 + i * 19, 48, 14, -260)]
        return formes + [(76, 48, 52, 7, 500), (180, 48, 52, 7, 500)]
    if code == "SCT":
        return [(128, 132, 118, 88, 900), (128, 132, 110, 80, 350), (88, 112, 58, 46, 420), (188, 100, 26, 28, 380),
                (88, 172, 17, 24, 520), (170, 172, 17, 24, 520), (128, 178, 20, 18, 1300), (128, 200, 6, 16, 1100),
                (118, 146, 9, 9, 700), (142, 146, 10, 8, 500), (140, 98, 22, 13, -500), (70, 100, 5, 4, 250), (102, 122, 6, 4, 250)]
    return [(128, 128, 88, 112, 1500), (128, 128, 82, 106, -1100), (128, 128, 76, 100, 900), (128, 128, 58, 80, 500),
            (114, 118, 9, 30, -1300), (142, 118, 9, 30, -1300), (104, 150, 14, 10, -250), (152, 150, 14, 10, -250),
            (128, 128, 2, 98, -700), (100, 84, 24, 5, -250), (156, 84, 24, 5, -250), (92, 188, 24, 5, -250), (164, 188, 24, 5, -250)]


def pixels(code, graine):
    """Image de 256 x 256 points sur 12 bits. Chaque ligne est une somme cumulée, donc le calcul reste rapide."""
    alea = random.Random(graine)
    decalage, bruit = alea.randint(-4, 4), [alea.randint(-55, 55) for _ in range(COTE * 7 + 13)]
    formes, sortie = [], bytearray()
    for x, y, a, b, v in _formes(code):  # trois ellipses emboîtées adoucissent le bord
        formes += [(x + decalage, y, a * k, b * k, v // 3) for k in (1.0, 0.97, 0.94)]
    for y in range(COTE):
        pas = [0] * (COTE + 1)
        for cx, cy, a, b, v in formes:
            t = 1 - ((y - cy) / b) ** 2
            if t > 0:
                demi = a * t ** 0.5
                g, d = max(0, min(COTE, round(cx - demi))), max(0, min(COTE, round(cx + demi)))
                pas[g] += v
                pas[d] -= v
        debut = (y * 611) % (len(bruit) - COTE)
        ligne = [max(0, min(4095, 300 + s + n)) for s, n in zip(accumulate(pas[:COTE]), bruit[debut:debut + COTE])]
        sortie += struct.pack(f"<{COTE}H", *ligne)
    return bytes(sortie)


# ---------- Fichier DICOM ----------
def _element(groupe, numero, vr, valeur):
    if isinstance(valeur, int):
        valeur = struct.pack("<H", valeur)
    elif isinstance(valeur, str):
        valeur = valeur.encode("utf-8")
    if len(valeur) % 2:
        valeur += b"\0" if vr in ("UI", "OB") else b" "
    entete = struct.pack("<HH2s", groupe, numero, vr.encode())
    longueur = struct.pack("<HI", 0, len(valeur)) if vr in ("OB", "OW") else struct.pack("<H", len(valeur))
    return entete + longueur + valeur


def _nom_dicom(p):
    return f"{p['nom']}^{p['prenom']}".replace("\\", " ")[:64]


def fichier_dicom(examen, patient, medecin):
    modalite, region, centre, largeur = EXAMENS[examen["code"]]
    classe, sop = CLASSES[modalite], _uid(examen["etude_uid"], "image", 1)
    jour = examen["date_examen"].replace("-", "")
    meta = (_element(2, 0x01, "OB", b"\0\1") + _element(2, 0x02, "UI", classe) + _element(2, 0x03, "UI", sop)
            + _element(2, 0x10, "UI", "1.2.840.10008.1.2.1") + _element(2, 0x12, "UI", _uid("Jisr")) + _element(2, 0x13, "SH", "JISR"))
    donnees = b"".join(_element(*e) for e in [
        (0x08, 0x05, "CS", "ISO_IR 192"), (0x08, 0x08, "CS", "DERIVED\\SECONDARY"), (0x08, 0x16, "UI", classe), (0x08, 0x18, "UI", sop),
        (0x08, 0x20, "DA", jour), (0x08, 0x30, "TM", "090000"), (0x08, 0x50, "SH", examen["numero"]), (0x08, 0x60, "CS", modalite),
        (0x08, 0x70, "LO", "Jisr Sehha, image simulee"), (0x08, 0x80, "LO", interop.ETABLISSEMENT), (0x08, 0x90, "PN", medecin["nom"]),
        (0x08, 0x1030, "LO", examen["libelle"][:64]),
        (0x10, 0x10, "PN", _nom_dicom(patient)), (0x10, 0x20, "LO", patient["id_patient"]),
        (0x10, 0x30, "DA", patient["date_naissance"].replace("-", "")), (0x10, 0x40, "CS", patient["sexe"]),
        (0x18, 0x15, "CS", region),
        (0x20, 0x0D, "UI", examen["etude_uid"]), (0x20, 0x0E, "UI", _uid(examen["etude_uid"], "serie", 1)),
        (0x20, 0x10, "SH", examen["numero"]), (0x20, 0x11, "IS", "1"), (0x20, 0x13, "IS", "1"),
        (0x20, 0x4000, "LT", "Image calculée, sans valeur médicale."),
        (0x28, 0x02, "US", 1), (0x28, 0x04, "CS", "MONOCHROME2"), (0x28, 0x10, "US", COTE), (0x28, 0x11, "US", COTE),
        (0x28, 0x30, "DS", "1.5\\1.5"), (0x28, 0x100, "US", 16), (0x28, 0x101, "US", 12), (0x28, 0x102, "US", 11), (0x28, 0x103, "US", 0),
        (0x28, 0x1050, "DS", str(centre)), (0x28, 0x1051, "DS", str(largeur)),
        (0x7FE0, 0x10, "OW", pixels(examen["code"], examen["etude_uid"]))])
    return b"\0" * 128 + b"DICM" + _element(2, 0, "UL", struct.pack("<I", len(meta))) + meta + donnees


# ---------- Circuit ----------
def _lire(connexion, id_examen):
    e = connexion.execute("""SELECT e.*, t.libelle, c.id_patient, c.inpe FROM Examen e JOIN Tarif t USING (code)
        JOIN Consultation c USING (id_consultation) WHERE id_examen=?""", (id_examen,)).fetchone()
    if e is None:
        raise LookupError("Examen introuvable.")
    return dict(e)


def demander(connexion, id_c, code, indication):
    c = connexion.execute("SELECT id_patient FROM Consultation WHERE id_consultation=?", (id_c,)).fetchone()
    if c is None or code not in EXAMENS:
        raise ValueError("Consultation ou examen inconnu.")
    if not indication.strip():
        raise ValueError("L’indication est obligatoire : elle guide le radiologue.")
    if connexion.execute("SELECT 1 FROM Examen WHERE id_consultation=? AND code=?", (id_c, code)).fetchone():
        raise ValueError("Cet examen est déjà demandé pour cette consultation.")
    jour, ipp = droits.date_simulee(connexion), c[0]
    rang = connexion.execute("SELECT COALESCE(MAX(id_examen),0)+1 FROM Examen").fetchone()[0]
    numero = f"IMG{int(rang):05d}"
    connexion.execute("INSERT INTO Examen (id_consultation,code,numero,etude_uid,indication,date_demande) VALUES (?,?,?,?,?,?)",
                      (id_c, code, numero, _uid(ipp, id_c, code, numero), indication.strip()[:300], jour))
    tarif = connexion.execute("SELECT * FROM Tarif WHERE code=?", (code,)).fetchone()
    message = interop.hl7_demande(his.patient(connexion, ipp), numero, tarif, jour, interop.prochain_numero(connexion), "PACS")
    interop.enregistrer(connexion, jour, "SIH", "PACS", "HL7 v2", "ORM^O01", message, ipp)
    return ipp


def lister(connexion, id_consultation=None):
    filtre = "WHERE e.id_consultation=?" if id_consultation else ""
    lignes = connexion.execute(f"""SELECT e.*, t.libelle, p.id_patient, p.nom, p.prenom, p.date_naissance, p.cin, m.nom AS medecin
        FROM Examen e JOIN Tarif t USING (code) JOIN Consultation c USING (id_consultation)
        JOIN Patient p USING (id_patient) JOIN Professionnel m USING (inpe) {filtre} ORDER BY e.id_examen DESC""",
                               (id_consultation,) if id_consultation else ()).fetchall()
    return [dict(l) | {"modalite": EXAMENS[l["code"]][0]} for l in lignes]


def acquerir(connexion, id_examen):
    """L'appareil envoie l'image au PACS (C-STORE) et l'acte rejoint la feuille de soins."""
    e = _lire(connexion, id_examen)
    if e["statut"] != "Demandé":
        raise ValueError("Les images de cet examen sont déjà archivées.")
    connexion.execute("UPDATE Examen SET statut='Images reçues', date_examen=? WHERE id_examen=?", (droits.date_simulee(connexion), id_examen))
    fse.ajouter_acte(connexion, e["id_consultation"], e["code"], 1)
    return e["id_patient"]


def conclure(connexion, id_examen, compte_rendu):
    e = _lire(connexion, id_examen)
    if e["statut"] == "Demandé":
        raise ValueError("Recevoir les images avant de rédiger le compte rendu.")
    if not compte_rendu.strip():
        raise ValueError("Le compte rendu est vide.")
    connexion.execute("UPDATE Examen SET statut='Interprété', compte_rendu=? WHERE id_examen=?", (compte_rendu.strip()[:2000], id_examen))
    return e["id_patient"]


def image(connexion, id_examen):
    e = _lire(connexion, id_examen)
    if e["statut"] == "Demandé":
        raise ValueError("Les images ne sont pas encore reçues.")
    medecin = connexion.execute("SELECT nom FROM Professionnel WHERE inpe=?", (e["inpe"],)).fetchone()
    p = his.patient(connexion, e["id_patient"])
    fiche = {c: e[c] for c in ("id_examen", "numero", "code", "libelle", "statut", "indication", "compte_rendu", "date_examen", "id_patient")}
    return fiche | {"nom": p["nom"], "prenom": p["prenom"], "date_naissance": p["date_naissance"], "cin": p["cin"],
                    "dicom": base64.b64encode(fichier_dicom(e, p, medecin)).decode()}
