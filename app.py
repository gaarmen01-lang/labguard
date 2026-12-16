"""Serveur web de Labguard (bibliothèque standard Python + pypdf).

Usage : python app.py   puis ouvrir http://localhost:8000

Variables d'environnement :
- ADMIN_PASSWORD : mot de passe de l'espace admin (sans elle, l'admin est désactivé).
- BLOB_READ_WRITE_TOKEN : stockage Vercel Blob des documents ajoutés (en ligne).
- ANTHROPIC_API_KEY : active le mode Claude (sinon mode hors ligne).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import threading
import time
from dataclasses import asdict
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import stockage
from rag import (MODES_RECHERCHE, Index, Passage, VecteursVoyage, attendre_limite_voyage,
                 claude_disponible, lire_pdf, repondre)

RACINE = Path(__file__).parent
EXEMPLES = RACINE / "corpus" / "pdf"  # 100 documents fictifs livrés avec le code (corpus de test)
TAILLE_MAX = 4 * 1024 * 1024        # Vercel refuse les requêtes de plus de 4,5 Mo
DUREE_SESSION = 8 * 3600            # une connexion admin dure 8 heures
VERIF_STOCKAGE = 300                # secondes entre deux vérifications du stockage
VECTEURS = "_vecteurs.json"         # cache des vecteurs Voyage AI (dans le stockage)


# --------------------------------------------------------------------------
# Bibliothèque : documents d'exemple + documents ajoutés par l'admin
# --------------------------------------------------------------------------
class Bibliotheque:
    def __init__(self):
        self.verrou = threading.Lock()
        self.stock = stockage.ouvrir(RACINE)
        self.exemples = {}
        for pdf in sorted(EXEMPLES.glob("*.pdf")):
            self.exemples[pdf.stem] = lire_pdf(pdf)
        self.ajoutes: dict[str, list[Passage]] = {}
        self.infos_ajoutes: dict[str, dict] = {}
        self.version = None
        self.prochaine_verif = 0.0
        self.erreur_stockage = None
        self._charger_vecteurs()
        self.index = self._index([p for ps in self.exemples.values() for p in ps])
        self.actualiser(force=True)

    # ---- cache des vecteurs Voyage (fichier _vecteurs.json à côté des documents) ----
    def _charger_vecteurs(self) -> None:
        if not (os.environ.get("VOYAGE_API_KEY") and self.stock):
            return
        try:
            VecteursVoyage.charger(self.stock.lire(VECTEURS))
        except Exception:
            pass  # pas encore de cache : les vecteurs seront calculés

    def _index(self, passages: list[Passage]) -> Index:
        index = Index(passages)
        if VecteursVoyage.modifie and self.stock:
            try:
                self.stock.ecrire_donnees(VECTEURS, VecteursVoyage.exporter())
            except Exception:
                pass  # on réessaiera au prochain calcul
        return index

    def completer_vecteurs(self) -> Index:
        """Relance le calcul des vecteurs Voyage manquants (il reprend là où il s'était arrêté)."""
        with self.verrou:
            p = self.index.progression_voyage
            if os.environ.get("VOYAGE_API_KEY") and (p is None or p[0] < p[1]):
                self.index = self._index(self.index.passages)
        return self.index

    def etat(self) -> dict:
        i = self.index
        return {"documents": len(self.exemples) + len(self.ajoutes), "sections": len(i.passages),
                "mode": "Claude" if claude_disponible() else "hors ligne",
                "recherche": f"{i.mode} · vecteurs : {i.vecteurs.nom}",
                "voyage_cle": bool(os.environ.get("VOYAGE_API_KEY")),
                "voyage_vecteurs": list(i.progression_voyage) if i.progression_voyage else None,
                "avertissement": i.avertissement}

    def _appliquer(self, docs: dict) -> None:
        ajoutes, infos = {}, {}
        for nom, d in docs.items():
            code = Path(nom).stem
            if code in self.exemples:
                continue
            ajoutes[code] = [Passage(**p) for p in d.get("passages", [])]
            infos[code] = {"nom": nom, "taille": d.get("taille"), "date": d.get("date")}
        self.ajoutes, self.infos_ajoutes = ajoutes, infos
        self.index = self._index([p for ps in [*self.exemples.values(), *ajoutes.values()] for p in ps])

    def _reconstruire(self) -> None:
        """Refait _index.json à partir des PDF présents (après un ajout ou une suppression)."""
        connus = {i["nom"]: (i, self.ajoutes.get(c, [])) for c, i in self.infos_ajoutes.items()}
        docs = {}
        for f in self.stock.fichiers():
            code = Path(f["nom"]).stem
            if code in self.exemples:
                continue
            info, passages = connus.get(f["nom"], (None, None))
            if info is None or info.get("taille") != f["taille"]:
                try:
                    passages = lire_pdf(self.stock.lire(f["nom"]), code)
                except Exception:
                    passages = []
            docs[f["nom"]] = {"taille": f["taille"], "date": f["date"],
                              "passages": [asdict(p) for p in passages]}
        self.stock.ecrire_index({"format": 1, "documents": docs})
        self._appliquer(docs)
        self.version = self.stock.version()

    def actualiser(self, force: bool = False) -> Index:
        """Recharge les documents ajoutés si _index.json a changé (même depuis une autre instance)."""
        if self.stock is None or (not force and time.time() < self.prochaine_verif):
            return self.index
        with self.verrou:
            self.prochaine_verif = time.time() + VERIF_STOCKAGE
            try:
                v = self.stock.version()
                if v is None:
                    self._reconstruire()
                elif v != self.version:
                    contenu, v_lu = self.stock.lire_index()
                    self._appliquer(contenu.get("documents", {}))
                    if v_lu is None or v_lu == v:
                        self.version = v
                    else:  # copie en cache pas encore à jour : on relira dans une minute
                        self.prochaine_verif = time.time() + 60
                self.erreur_stockage = None
            except Exception as e:  # stockage injoignable : on garde l'index précédent
                self.erreur_stockage = type(e).__name__
        return self.index

    def ajouter(self, nom: str, data: bytes, passages: list[Passage]) -> None:
        with self.verrou:
            self.stock.ecrire(nom, data)
            code = Path(nom).stem
            self.infos_ajoutes[code] = {"nom": nom, "taille": len(data), "date": time.time()}
            self.ajoutes[code] = passages
            self._reconstruire()

    def supprimer(self, code: str) -> None:
        with self.verrou:
            self.stock.supprimer(self.infos_ajoutes[code]["nom"])
            self._reconstruire()

    def liste(self) -> list[dict]:
        docs = []
        for code, ps in self.exemples.items():
            docs.append({"code": code, "titre": ps[0].titre if ps else code, "sections": len(ps),
                         "origine": "exemple", "supprimable": False})
        for code, ps in self.ajoutes.items():
            f = self.infos_ajoutes.get(code, {})
            docs.append({"code": code, "titre": ps[0].titre if ps else code, "sections": len(ps),
                         "origine": "ajouté", "supprimable": True, "taille": f.get("taille"),
                         "date": f.get("date"), "lisible": bool(ps)})
        return docs

    def pdf(self, code: str) -> bytes | None:
        if code in self.exemples:
            return (EXEMPLES / f"{code}.pdf").read_bytes()
        if code in self.infos_ajoutes and self.stock is not None:
            return self.stock.lire(self.infos_ajoutes[code]["nom"])
        return None


BIB = Bibliotheque()


# --------------------------------------------------------------------------
# Session admin : cookie signé, valable 8 heures
# --------------------------------------------------------------------------
TENTATIVES: dict[str, list[float]] = {}


def _cle() -> bytes | None:
    mdp = os.environ.get("ADMIN_PASSWORD", "")
    return hashlib.sha256(("labguard-admin:" + mdp).encode()).digest() if mdp else None


def jeton_admin() -> str:
    exp = str(int(time.time()) + DUREE_SESSION)
    sig = hmac.new(_cle(), f"admin:{exp}".encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def jeton_valide(jeton: str | None) -> bool:
    cle = _cle()
    if not cle or not jeton or "." not in jeton:
        return False
    exp, sig = jeton.split(".", 1)
    attendu = hmac.new(cle, f"admin:{exp}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, attendu) and exp.isdigit() and int(exp) > time.time()


def nom_valide(nom: str) -> str | None:
    """Nom de fichier sûr : lettres, chiffres, tirets, points ; se termine par .pdf."""
    nom = Path(nom).name.strip().replace(" ", "-")
    nom = re.sub(r"[^A-Za-z0-9._-]", "", nom)
    if not nom.lower().endswith(".pdf") or len(nom) < 5 or len(nom) > 80 or nom.startswith("."):
        return None
    return nom[:-4] + ".pdf"


APPELS: dict[str, list[float]] = {}


def _limite(nom: str, nombre: int, periode: float) -> bool:
    """Vrai si l'appel est permis : au plus `nombre` appels par `periode` secondes (par instance)."""
    maintenant = time.time()
    recents = [t for t in APPELS.get(nom, []) if maintenant - t < periode]
    if len(recents) >= nombre:
        return False
    APPELS[nom] = recents + [maintenant]
    return True


def _repondre_avec_etat(index: Index, question: str, mode: str | None = None) -> dict:
    rep = repondre(index, question, mode)
    # Recherche réellement utilisée (pour vérifier que Voyage AI est actif)
    rep["recherche"] = f"{mode or index.mode} · vecteurs : {index.vecteurs.nom}"
    if index.repli:
        rep["recherche"] += f" · repli : {index.repli}"
    return rep


def _evaluation(index: Index, params: dict) -> dict:
    """Pose au site une tranche des questions de test et juge les réponses.

    Paramètres : jeu = principal | controle | nouveaux, debut, n (20 au plus),
    mode = bm25 | hybride | hybride+rerank (par défaut : celui du site), patient=1.
    Les vecteurs des questions sont demandés à Voyage en un seul appel par tranche,
    pour rester sous la limite de débit d'un compte gratuit.
    """
    from evaluation import _jeux_corpus, juger
    jeux = dict(zip(["principal", "controle", "nouveaux"], _jeux_corpus().values()))
    questions = jeux.get(params.get("jeu", "nouveaux"))
    if questions is None:
        return {"erreur": f"jeu inconnu, choisir parmi {list(jeux)}"}
    debut = max(int(params.get("debut", 0) or 0), 0)
    n = min(max(int(params.get("n", 20) or 20), 1), 20)
    mode = params.get("mode") if params.get("mode") in MODES_RECHERCHE else None
    tranche = questions[debut:debut + n]
    # patient=1 : si Voyage limite le débit, on attend au lieu de passer en repli, et on
    # s'arrête avant la limite de temps de Vercel ; « suivant » dit où reprendre.
    patient = params.get("patient") in ("1", "oui", "true")
    fin = time.time() + 40 if patient else 0.0
    attendre_limite_voyage(fin)
    resultats = []
    try:
        if index.voyage_actif and (mode or index.mode) != "bm25":
            try:  # patient : les vecteurs de tout le jeu en un appel, gardés pour la suite
                VecteursVoyage.prechauffer([index.reecrire(x["q"]) for x in (questions if patient else tranche)])
            except Exception:
                pass  # chaque question retentera, avec repli BM25 si Voyage refuse
        for item in tranche:
            if patient and resultats and time.time() > fin - 5:
                break
            r = _repondre_avec_etat(index, item["q"], mode)
            if patient and "repli" in (r.get("recherche") or ""):
                break  # pas comptée : ce ne serait pas une mesure de Voyage
            resultats.append({"q": item["q"], **juger(item, r), "recherche": r.get("recherche")})
    finally:
        attendre_limite_voyage(0.0)
    suivant = debut + len(resultats)
    from collections import Counter
    bilan = dict(Counter(x["etat"] for x in resultats))
    bilan["source1 correcte"] = sum(1 for x in resultats if x["source1"])
    bilan["archive citée"] = sum(1 for x in resultats if x["archive"])
    bilan["sans Voyage (repli)"] = sum(1 for x in resultats if "repli" in (x["recherche"] or ""))
    return {"jeu": params.get("jeu", "nouveaux"), "total": len(questions), "debut": debut,
            "suivant": suivant if suivant < len(questions) else None,
            "recherche": f"{mode or index.mode} · vecteurs : {index.vecteurs.nom}",
            "bilan": bilan, "resultats": resultats}


# --------------------------------------------------------------------------
# Serveur HTTP
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    @property
    def route(self) -> str:
        """Chemin demandé, sans paramètres de requête."""
        return unquote(urlsplit(self.path).path)

    @property
    def parametres(self) -> dict:
        from urllib.parse import parse_qs
        return {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}

    def _send(self, code, body: bytes, ctype: str, entetes: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (entetes or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200, entetes=None):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8", entetes)

    def _corps(self, maxi: int) -> bytes | None:
        n = int(self.headers.get("Content-Length") or 0)
        if n > maxi:
            return None
        return self.rfile.read(n) if n else b""

    def _ip(self) -> str:
        return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()

    def _admin(self) -> bool:
        c = SimpleCookie(self.headers.get("Cookie") or "")
        return jeton_valide(c["lg_admin"].value if "lg_admin" in c else None)

    def _cookie(self, valeur: str, age: int) -> dict:
        secure = "; Secure" if os.environ.get("VERCEL") else ""
        return {"Set-Cookie": f"lg_admin={valeur}; Max-Age={age}; Path=/; HttpOnly; SameSite=Strict{secure}"}

    def _exiger_admin(self) -> bool:
        """Toute action admin exige la session ET l'en-tête X-Labguard (protection CSRF)."""
        if not self._admin() or self.headers.get("X-Labguard") != "1":
            self._json({"erreur": "Connexion admin requise."}, 401)
            return False
        return True

    # ---------------------------------------------------------------- GET
    def do_GET(self):
        r = self.route
        if r in ("/", "/index.html"):
            return self._send(200, (RACINE / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if r == "/api/etat":  # état public : nombre de documents, recherche utilisée, Voyage AI
            return self._json(BIB.etat())
        if r == "/api/voyage/indexer":  # reprend le calcul des vecteurs Voyage manquants
            if not _limite("indexer", 6, 60):
                return self._json({"erreur": "trop d'appels, réessaie dans une minute"}, 429)
            BIB.completer_vecteurs()
            return self._json(BIB.etat())
        if r == "/api/evaluation":  # questions de test posées au site lui-même (voir evaluation.py)
            if not _limite("evaluation", 150, 3600):
                return self._json({"erreur": "trop d'appels, réessaie plus tard"}, 429)
            return self._json(_evaluation(BIB.actualiser(), self.parametres))
        if r == "/api/admin/etat":
            return self._json({"configure": bool(_cle()), "connecte": self._admin()})
        if r == "/api/admin/documents":
            if not self._exiger_admin():
                return
            index = BIB.actualiser(force=True)
            return self._json({
                "documents": BIB.liste(),
                "sections": len(index.passages),
                "mode": "Claude" if claude_disponible() else "hors ligne",
                "recherche": f"{index.mode} · vecteurs : {index.vecteurs.nom}",
                "avertissement": index.avertissement,
                "stockage": BIB.stock.nom if BIB.stock else None,
                "erreur_stockage": BIB.erreur_stockage,
                "taille_max": TAILLE_MAX,
            })
        if r.startswith("/api/doc/"):
            code = r[len("/api/doc/"):]
            secs = BIB.actualiser().document(code)
            if not secs:
                return self._json({"erreur": "introuvable"}, 404)
            return self._json({"code": code, "titre": secs[0].titre, "exemple": code in BIB.exemples,
                               "sections": [{"section": p.section, "page": p.page, "phrases": p.phrases} for p in secs]})
        if r.startswith("/docs/"):
            code = Path(r[len("/docs/"):]).stem
            data = BIB.pdf(code)
            if data is None:
                return self._json({"erreur": "introuvable"}, 404)
            return self._send(200, data, "application/pdf",
                              {"Content-Disposition": f'inline; filename="{code}.pdf"'})
        return self._json({"erreur": "introuvable"}, 404)

    # ---------------------------------------------------------------- POST
    def do_POST(self):
        r = self.route
        if r == "/api/ask":
            corps = self._corps(10_000)
            if corps is None:
                return self._json({"erreur": "question trop longue"}, 413)
            try:
                question = (json.loads(corps or b"{}").get("question") or "").strip()
            except (json.JSONDecodeError, AttributeError):
                return self._json({"erreur": "requête invalide"}, 400)
            if not question:
                return self._json({"erreur": "question vide"}, 400)
            return self._json(_repondre_avec_etat(BIB.actualiser(), question[:1000]))

        if r == "/api/admin/connexion":
            if not _cle():
                return self._json({"erreur": "L'admin n'est pas configuré (variable ADMIN_PASSWORD absente)."}, 503)
            ip, maintenant = self._ip(), time.time()
            essais = [t for t in TENTATIVES.get(ip, []) if maintenant - t < 600]
            if len(essais) >= 5:
                return self._json({"erreur": "Trop d'essais. Réessaie dans 10 minutes."}, 429)
            corps = self._corps(2_000) or b"{}"
            try:
                mdp = str(json.loads(corps).get("motdepasse") or "")
            except (json.JSONDecodeError, AttributeError):
                mdp = ""
            if hmac.compare_digest(mdp.encode(), os.environ.get("ADMIN_PASSWORD", "").encode()):
                TENTATIVES.pop(ip, None)
                return self._json({"ok": True}, entetes=self._cookie(jeton_admin(), DUREE_SESSION))
            TENTATIVES[ip] = essais + [maintenant]
            time.sleep(1)
            return self._json({"erreur": "Mot de passe incorrect."}, 401)

        if r == "/api/admin/deconnexion":
            return self._json({"ok": True}, entetes=self._cookie("", 0))

        if r == "/api/admin/documents":
            if not self._exiger_admin():
                return
            if BIB.stock is None:
                return self._json({"erreur": "Aucun stockage configuré : impossible d'enregistrer le document."}, 503)
            nom = nom_valide(unquote(self.headers.get("X-Nom-Fichier") or ""))
            if not nom:
                return self._json({"erreur": "Nom de fichier invalide : il doit se terminer par .pdf."}, 400)
            code = nom[:-4]
            BIB.actualiser(force=True)
            if code in BIB.exemples or code in BIB.ajoutes:
                return self._json({"erreur": f"Un document « {code} » existe déjà. Supprime-le d'abord ou renomme le fichier."}, 409)
            data = self._corps(TAILLE_MAX)
            if data is None:
                return self._json({"erreur": "Fichier trop lourd (4 Mo maximum)."}, 413)
            if not data.startswith(b"%PDF"):
                return self._json({"erreur": "Ce fichier n'est pas un PDF."}, 400)
            try:
                passages = lire_pdf(data, code)
            except Exception:
                return self._json({"erreur": "PDF illisible ou protégé."}, 400)
            if not passages:
                return self._json({"erreur": "Aucun texte trouvé : PDF scanné (image) non pris en charge."}, 400)
            try:
                BIB.ajouter(nom, data, passages)
            except Exception as e:
                return self._json({"erreur": f"Échec de l'enregistrement ({type(e).__name__})."}, 502)
            return self._json({"ok": True, "code": code, "sections": len(passages)})

        return self._json({"erreur": "introuvable"}, 404)

    # ---------------------------------------------------------------- DELETE
    def do_DELETE(self):
        r = self.route
        if not r.startswith("/api/admin/documents/"):
            return self._json({"erreur": "introuvable"}, 404)
        if not self._exiger_admin():
            return
        code = Path(r[len("/api/admin/documents/"):]).name
        if code in BIB.exemples:
            return self._json({"erreur": "Les documents d'exemple ne peuvent pas être supprimés."}, 400)
        info = BIB.infos_ajoutes.get(code)
        if not info or BIB.stock is None:
            return self._json({"erreur": "Document introuvable."}, 404)
        try:
            BIB.supprimer(code)
        except Exception as e:
            return self._json({"erreur": f"Échec de la suppression ({type(e).__name__})."}, 502)
        return self._json({"ok": True})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Labguard : {len(BIB.index.passages)} passages indexés, mode "
          f"{'Claude' if claude_disponible() else 'hors ligne'}, stockage : "
          f"{BIB.stock.nom if BIB.stock else 'aucun'}, admin : {'activé' if _cle() else 'désactivé (ADMIN_PASSWORD absent)'}.")
    print(f"Ouvre http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
