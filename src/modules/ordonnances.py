"""Ordonnances et alertes d'allergie.

Règles de démonstration : elles aident le médecin et ne remplacent pas une base de médicaments officielle.
"""
import unicodedata

from modules import droits, his

MEDICAMENTS = {  # code : (nom, famille)
    "PARA500": ("Paracétamol 500 mg, comprimé", "paracétamol"),
    "AMOX1G": ("Amoxicilline 1 g, comprimé", "pénicilline"),
    "AMOXCL1G": ("Amoxicilline et acide clavulanique 1 g, sachet", "pénicilline"),
    "CEFIX200": ("Céfixime 200 mg, comprimé", "céphalosporine"),
    "AZI250": ("Azithromycine 250 mg, comprimé", "macrolide"),
    "ASP100": ("Aspirine 100 mg, comprimé", "aspirine"),
    "IBU400": ("Ibuprofène 400 mg, comprimé", "anti-inflammatoire"),
    "METF850": ("Metformine 850 mg, comprimé", "biguanide"),
    "LEVO50": ("Lévothyroxine 50 µg, comprimé", "hormone thyroïdienne"),
    "AMLO5": ("Amlodipine 5 mg, comprimé", "inhibiteur calcique"),
    "SALB100": ("Salbutamol 100 µg, inhalateur", "bronchodilatateur"),
}
# allergie déclarée : {famille : (niveau, explication)}
ALLERGIES = {
    "penicilline": {"pénicilline": ("interdit", "Le patient est allergique à la pénicilline."),
                    "céphalosporine": ("prudence", "Réaction croisée possible entre pénicilline et céphalosporine.")},
    "aspirine": {"aspirine": ("interdit", "Le patient est allergique à l’aspirine."),
                 "anti-inflammatoire": ("interdit", "Réaction croisée fréquente entre aspirine et anti-inflammatoires.")},
}
ALLERGIES["amoxicilline"] = ALLERGIES["penicilline"]


def _simple(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if not unicodedata.combining(c))


def verifier(allergies, codes):
    """Une alerte par problème. « interdit » bloque l'ordonnance, « prudence » demande une justification."""
    alertes = []
    declarees = [a.strip() for a in allergies.replace(";", ",").split(",") if a.strip()]
    for declaree in declarees:
        regles = next((r for mot, r in ALLERGIES.items() if mot in _simple(declaree)), None)
        if regles is None:
            alertes.append({"niveau": "prudence", "medicament": "", "texte": f"Allergie « {declaree} » hors des règles automatiques : vérifier chaque médicament."})
            continue
        for code in codes:
            nom, famille = MEDICAMENTS[code]
            if famille in regles:
                niveau, texte = regles[famille]
                alertes.append({"niveau": niveau, "medicament": nom, "texte": texte})
    return alertes


def _codes(lignes):
    if not isinstance(lignes, list) or not 1 <= len(lignes) <= 10:
        raise ValueError("Une ordonnance contient de 1 à 10 médicaments.")
    codes = [l["code"] for l in lignes]
    if any(c not in MEDICAMENTS for c in codes):
        raise ValueError("Médicament inconnu.")
    if len(set(codes)) < len(codes):
        raise ValueError("Un médicament est inscrit deux fois.")
    return codes


def controler(connexion, id_c, lignes):
    c = connexion.execute("SELECT id_patient FROM Consultation WHERE id_consultation=?", (id_c,)).fetchone()
    if c is None:
        raise LookupError("Consultation introuvable.")
    return verifier(his.patient(connexion, c[0])["allergies"] or "", _codes(lignes))


def prescrire(connexion, id_c, lignes, justification=""):
    alertes = controler(connexion, id_c, lignes)
    interdits = [a for a in alertes if a["niveau"] == "interdit"]
    if interdits:
        raise ValueError("Ordonnance bloquée. " + " ".join(f"{a['medicament']} : {a['texte']}" for a in interdits))
    if alertes and not justification.strip():
        raise ValueError("Une alerte demande une justification écrite.")
    for l in lignes:
        if not str(l["posologie"]).strip() or not 1 <= int(l["jours"]) <= 180:
            raise ValueError("Chaque médicament demande une posologie et une durée de 1 à 180 jours.")
    id_o = connexion.execute("INSERT INTO Ordonnance (id_consultation,date,justification) VALUES (?,?,?)",
                             (id_c, droits.date_simulee(connexion), justification.strip()[:300] if alertes else "")).lastrowid
    for l in lignes:
        connexion.execute("INSERT INTO LigneOrdonnance (id_ordonnance,code,posologie,jours) VALUES (?,?,?,?)",
                          (id_o, l["code"], str(l["posologie"]).strip()[:200], int(l["jours"])))
    return connexion.execute("SELECT id_patient FROM Consultation WHERE id_consultation=?", (id_c,)).fetchone()[0], id_o


def lister(connexion, id_consultation):
    sortie = []
    for o in connexion.execute("SELECT * FROM Ordonnance WHERE id_consultation=? ORDER BY id_ordonnance DESC", (id_consultation,)).fetchall():
        lignes = connexion.execute("SELECT code,posologie,jours FROM LigneOrdonnance WHERE id_ordonnance=? ORDER BY id_ligne", (o["id_ordonnance"],)).fetchall()
        sortie.append(dict(o) | {"lignes": [dict(l) | {"nom": MEDICAMENTS[l["code"]][0]} for l in lignes]})
    return sortie
