"""Entrée Cloudflare. Chaque hôpital d'essai vit dans son propre Durable Object, avec sa base SQLite."""
import json
import secrets
from urllib.parse import urlsplit

from js import Headers, Response as ReponseJS
from pyodide.ffi import create_once_callable
from workers import DurableObject, WorkerEntrypoint

import api
import database
from base import ConnexionCloudflare

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sans I, L, O, 0 ni 1
VIE_JOURS = 30
CORPS_MAX = 50_000


class Annuler(Exception):
    pass


class Espace(DurableObject):
    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        self.cx = ConnexionCloudflare(ctx.storage.sql)

    def _repousser_fin(self):
        from js import Date
        self.ctx.storage.setAlarm(Date.now() + VIE_JOURS * 86_400_000)

    def _transaction(self, action):
        """Tout est enregistré, ou rien : une erreur annule les écritures déjà faites."""
        sortie = []

        def dedans():
            sortie.append(action())
            if sortie[0][0] >= 400 and sortie[0][0] != 401:  # 401 : le compteur d'échecs doit rester
                raise Annuler
        try:
            self.ctx.storage.transactionSync(create_once_callable(dedans))
        except Exception:
            if not sortie:  # refus de la base elle-même : rien n'a été écrit
                return 500, {"erreur": "L’enregistrement a échoué. Rien n’a été modifié."}, None
        return sortie[0]

    async def creer(self):
        if not database.est_vide(self.cx):
            return False
        self._transaction(lambda: (200, database.initialiser(self.cx)))
        self._repousser_fin()
        return True

    async def appel(self, methode, adresse, corps, jeton):
        if database.est_vide(self.cx):
            return json.dumps([404, {"erreur": "Cet espace n’existe pas ou a été effacé."}, None])
        self._transaction(lambda: (200, database.mettre_a_niveau(self.cx)))
        resultat = self._transaction(lambda: api.traiter(self.cx, methode, adresse, corps, jeton))
        if methode == "POST":
            self._repousser_fin()
        return json.dumps(resultat, ensure_ascii=False)

    async def alarm(self, *_):
        """Un espace oublié pendant trente jours est effacé."""
        self.ctx.storage.deleteAll()


def _cookies(entete):
    return dict(m.strip().split("=", 1) for m in (entete or "").split(";") if "=" in m)


def _repondre(code, objet, cookies=()):
    entetes = Headers.new()
    entetes.set("Content-Type", "application/json; charset=utf-8")
    entetes.set("Cache-Control", "no-store")
    entetes.set("X-Content-Type-Options", "nosniff")
    for nom, valeur, duree in cookies:
        entetes.append("Set-Cookie", f"{nom}={valeur}; Path=/; Max-Age={duree}; HttpOnly; Secure; SameSite=Lax")
    init = json_js({"status": code})
    init.headers = entetes
    return ReponseJS.new(json.dumps(objet, ensure_ascii=False), init)


def json_js(objet):
    from js import JSON
    return JSON.parse(json.dumps(objet))


class Default(WorkerEntrypoint):
    def _espace(self, code):
        return self.env.ESPACES.get(self.env.ESPACES.idFromName(code))

    async def on_fetch(self, request):
        url, methode = urlsplit(str(request.url)), str(request.method)
        origine = request.headers.get("Origin")
        if methode not in ("GET", "POST", "PUT", "DELETE"):
            return _repondre(405, {"erreur": "Méthode refusée."})
        if methode != "GET" and origine and urlsplit(origine).netloc != url.netloc:
            return _repondre(403, {"erreur": "Origine refusée."})
        corps = "" if methode == "GET" else str(await request.text())
        if len(corps) > CORPS_MAX:
            return _repondre(413, {"erreur": "Requête trop longue."})
        cookies = _cookies(request.headers.get("Cookie"))

        if url.path == "/api/espaces" and methode == "POST":
            adresse = request.headers.get("CF-Connecting-IP") or "?"
            if not (await self.env.LIMITE.limit(json_js({"key": adresse}))).success:
                return _repondre(429, {"erreur": "Trop d’espaces créés. Attendre une minute."})
            try:
                code = str(json.loads(corps or "{}").get("code", "")).strip().upper()
            except (ValueError, AttributeError):
                return _repondre(400, {"erreur": "Demande illisible."})
            if code:  # rejoindre un espace existant
                reponse = json.loads(str(await self._espace(code).appel("GET", "/api/etat", "", "")))
                if reponse[0] == 404:
                    return _repondre(404, {"erreur": "Aucun espace ne porte ce code."})
            else:
                code = "".join(secrets.choice(ALPHABET) for _ in range(8))
                await self._espace(code).creer()
            return _repondre(200, {"code": code}, [("jisr_espace", code, VIE_JOURS * 86400), ("jisr_session", "", 0)])

        code = cookies.get("jisr_espace", "")
        if not code:
            return _repondre(401, {"erreur": "Ouvrir d’abord un espace."})
        adresse = url.path + ("?" + url.query if url.query else "")
        statut, objet, jeton = json.loads(str(await self._espace(code).appel(methode, adresse, corps, cookies.get("jisr_session", ""))))
        if isinstance(objet, dict) and "moi" in objet:
            objet["espace"] = code
        pose = [] if jeton is None else [("jisr_session", jeton, 43200 if jeton else 0)]
        return _repondre(statut, objet, pose)
