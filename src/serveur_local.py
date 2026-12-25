"""Lancer Jisr Sehha sur son ordinateur, sans Cloudflare : python src/serveur_local.py [port]"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import sys
import threading
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api
import base
import database

RACINE = Path(__file__).resolve().parent.parent
PUBLIC = RACINE / "public"
VERROU = threading.Lock()


class Serveur(BaseHTTPRequestHandler):
    connexion = None

    def _envoyer(self, code, contenu, type_mime, cookies=()):
        self.send_response(code)
        self.send_header("Content-Type", type_mime)
        self.send_header("Content-Length", str(len(contenu)))
        self.send_header("Cache-Control", "no-store")
        for c in cookies:
            self.send_header("Set-Cookie", c + "; Path=/; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(contenu)

    def _json(self, code, objet, cookies=()):
        self._envoyer(code, json.dumps(objet, ensure_ascii=False).encode(), "application/json; charset=utf-8", cookies)

    def _api(self):
        taille = min(int(self.headers.get("Content-Length") or 0), 50_000)
        corps = self.rfile.read(taille).decode("utf-8", "replace") if taille else ""
        cookies = dict(m.strip().split("=", 1) for m in (self.headers.get("Cookie") or "").split(";") if "=" in m)
        if self.path == "/api/espaces":  # en local, il n'y a qu'un seul espace
            return self._json(200, {"code": "LOCAL"}, ["jisr_espace=LOCAL"])
        if "jisr_espace" not in cookies:
            return self._json(401, {"erreur": "Ouvrir d’abord un espace."})
        with VERROU:
            code, objet, jeton = api.traiter(self.connexion, self.command, self.path, corps, cookies.get("jisr_session", ""))
            self.connexion.commit() if code < 400 or code == 401 else self.connexion.rollback()
        if isinstance(objet, dict) and "moi" in objet:
            objet["espace"] = "LOCAL"
        self._json(code, objet, [] if jeton is None else [f"jisr_session={jeton}; Max-Age={43200 if jeton else 0}"])

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api()
        fichier = (PUBLIC / (self.path.split("?")[0].lstrip("/") or "index.html")).resolve()
        if not fichier.is_relative_to(PUBLIC) or not fichier.is_file():
            return self._envoyer(404, b"Page introuvable.", "text/plain; charset=utf-8")
        self._envoyer(200, fichier.read_bytes(), (mimetypes.guess_type(fichier.name)[0] or "application/octet-stream") + "; charset=utf-8")

    do_POST = do_PUT = do_DELETE = _api

    def log_message(self, *_):
        pass


def lancer(port=8000, chemin=RACINE / "jisr.db", navigateur=True):
    Serveur.connexion = base.ouvrir_locale(chemin)
    if database.est_vide(Serveur.connexion):
        database.initialiser(Serveur.connexion)
    database.mettre_a_niveau(Serveur.connexion)
    Serveur.connexion.commit()
    print(f"Jisr Sehha est prêt : http://localhost:{port}  (Ctrl+C pour arrêter)")
    if navigateur:
        webbrowser.open(f"http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Serveur).serve_forever()


if __name__ == "__main__":
    arguments = [a for a in sys.argv[1:] if a.isdigit()]
    lancer(int(arguments[0]) if arguments else 8000, navigateur="--sans-navigateur" not in sys.argv)
