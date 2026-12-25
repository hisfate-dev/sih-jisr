"""Accès à SQLite. Le même code métier tourne sur deux moteurs :
- le module sqlite3 de Python, comme en TP (serveur local et tests) ;
- la base SQLite d'un Durable Object, quand l'application est hébergée sur Cloudflare.
"""


def ouvrir_locale(chemin=":memory:"):
    import sqlite3  # seulement en local : absent chez Cloudflare
    connexion = sqlite3.connect(chemin, check_same_thread=False)
    connexion.row_factory = sqlite3.Row
    connexion.execute("PRAGMA foreign_keys = ON")
    return connexion


class Ligne(dict):
    """Ligne lisible par nom de colonne ou par position, comme sqlite3.Row."""

    def __getitem__(self, cle):
        return list(self.values())[cle] if isinstance(cle, int) else super().__getitem__(cle)


class Resultat:
    def __init__(self, lignes, modifiees, dernier_id):
        self._lignes, self.rowcount, self.lastrowid = iter(lignes), modifiees, dernier_id

    def fetchone(self):
        return next(self._lignes, None)

    def fetchall(self):
        return list(self._lignes)

    def __iter__(self):
        return self._lignes


def _valeur(v):
    return None if v is None or type(v).__name__ in ("JsNull", "JsUndefined") else v


class ConnexionCloudflare:
    """Reproduit la petite partie de sqlite3 dont le code métier a besoin."""

    def __init__(self, sql):
        self._sql = sql

    def execute(self, requete, valeurs=()):
        morceaux, liees = requete.split("?"), []
        if len(morceaux) - 1 != len(valeurs):
            raise ValueError("Nombre de paramètres incorrect.")
        texte = morceaux[0]
        for valeur, suite in zip(valeurs, morceaux[1:]):
            if valeur is None:
                texte += "NULL" + suite
            else:
                liees.append(int(valeur) if isinstance(valeur, bool) else valeur)
                texte += "?" + suite
        curseur = self._sql.exec(texte, *liees)
        colonnes = list(curseur.columnNames)
        lignes = [Ligne(zip(colonnes, (_valeur(v) for v in l))) for l in curseur.raw().toArray().to_py()]
        modifiees = dernier = 0
        if not requete.lstrip()[:6].upper().startswith("SELECT"):
            modifiees, dernier = self._sql.exec("SELECT changes(), last_insert_rowid()").raw().toArray().to_py()[0]
        return Resultat(lignes, int(modifiees), int(dernier))

    def executemany(self, requete, series):
        for valeurs in series:
            self.execute(requete, valeurs)

    def executescript(self, script):
        self._sql.exec(script)
