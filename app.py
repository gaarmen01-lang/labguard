"""Serveur web de Labguard (aucune dépendance web : bibliothèque standard Python).

Usage : python app.py   puis ouvrir http://localhost:8000
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from rag import Index, claude_disponible, repondre

RACINE = Path(__file__).parent
DOCS = RACINE / "docs"
INDEX = Index(DOCS)


class Handler(BaseHTTPRequestHandler):
    @property
    def route(self) -> str:
        """Chemin demandé, sans paramètres de requête."""
        return unquote(urlsplit(self.path).path)

    def _send(self, code, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if self.route in ("/", "/index.html"):
            self._send(200, (RACINE / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.route == "/api/info":
            docs = sorted({(p.doc, p.titre) for p in INDEX.passages})
            self._json({"mode": "Claude" if claude_disponible() else "hors ligne",
                        "sections": len(INDEX.passages),
                        "documents": [{"code": c, "titre": t} for c, t in docs]})
        elif self.route.startswith("/api/doc/"):
            code = self.route[len("/api/doc/"):]
            secs = INDEX.document(code)
            if not secs:
                return self._json({"erreur": "introuvable"}, 404)
            self._json({"code": code, "titre": secs[0].titre,
                        "sections": [{"section": p.section, "page": p.page, "phrases": p.phrases} for p in secs]})
        elif self.route.startswith("/docs/"):
            nom = Path(self.route[len("/docs/"):]).name  # empêche de sortir du dossier
            f = DOCS / nom
            if f.suffix == ".pdf" and f.is_file():
                self._send(200, f.read_bytes(), "application/pdf")
            else:
                self._json({"erreur": "introuvable"}, 404)
        else:
            self._json({"erreur": "introuvable"}, 404)

    def do_POST(self):
        if self.route != "/api/ask":
            return self._json({"erreur": "introuvable"}, 404)
        n = int(self.headers.get("Content-Length", 0))
        if n > 10_000:
            return self._json({"erreur": "question trop longue"}, 413)
        try:
            question = (json.loads(self.rfile.read(n) or b"{}").get("question") or "").strip()
        except json.JSONDecodeError:
            return self._json({"erreur": "requête invalide"}, 400)
        if not question:
            return self._json({"erreur": "question vide"}, 400)
        self._json(repondre(INDEX, question[:1000]))

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Labguard : {len(INDEX.passages)} passages indexés, mode "
          f"{'Claude' if claude_disponible() else 'hors ligne'}.")
    print(f"Ouvre http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
