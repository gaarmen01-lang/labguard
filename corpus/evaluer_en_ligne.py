"""Évalue le site EN LIGNE avec les questions de test (jeu d'origine + corpus de 100 PDF).

Sert à mesurer une configuration qu'on ne peut pas reproduire en local, par exemple
la recherche Voyage AI (clé VOYAGE_API_KEY définie seulement dans Vercel).
Pose chaque question à /api/ask et compte : réponses justes, manquées, à côté,
« je ne sais pas » corrects, inventions, versions archivées citées,
et si la 1re source affichée est la bonne.

Usage : python corpus/evaluer_en_ligne.py https://armeng-labguard.vercel.app [--detail]
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "corpus"))

from evaluation import _bon, _jeux_corpus, _norm  # noqa: E402


class _P:  # passage minimal pour réutiliser _bon()
    def __init__(self, doc, section):
        self.doc, self.section = doc, section


def demander(url: str, question: str) -> dict:
    req = urllib.request.Request(f"{url}/api/ask", data=json.dumps({"question": question}).encode(),
                                 headers={"Content-Type": "application/json"})
    for essai in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception:
            if essai == 2:
                raise
            time.sleep(3)
    return {}


def main(argv: list[str]) -> int:
    url = argv[0].rstrip("/")
    detail = "--detail" in argv
    recherche = set()
    for nom, questions in _jeux_corpus().items():
        m = dict(n=0, justes=0, cote=0, manquees=0, src1=0, n_abs=0, abst=0, inv=0, n_piege=0, arc=0)
        for item in questions:
            r = demander(url, item["q"])
            recherche.add(r.get("recherche", "?") + (" / " + r["avertissement"] if r.get("avertissement") else ""))
            sources = r.get("sources", [])
            if item.get("piege"):
                m["n_piege"] += 1
                m["arc"] += any(s["doc"].startswith("LG-ARC-") for s in sources)
            if item["attendu"] is None:
                m["n_abs"] += 1
                ok = not r.get("trouve")
                m["abst"] += ok
                m["inv"] += not ok
                etat = "OK" if ok else "INVENTE"
            else:
                m["n"] += 1
                m["src1"] += bool(sources) and _bon(_P(sources[0]["doc"], sources[0]["section"]), item["attendu"])
                if not r.get("trouve"):
                    m["manquees"] += 1
                    etat = "MANQUÉE"
                elif _norm(item["fait"]) in _norm(r.get("reponse", "")):
                    m["justes"] += 1
                    etat = "OK"
                else:
                    m["cote"] += 1
                    etat = "À CÔTÉ"
            if detail:
                print(f"  {etat:<8} {item['q']}")
        n, a = m["n"] or 1, m["n_abs"] or 1
        print(f"\n##### {nom} : {m['n']} avec réponse, {m['n_abs']} sans")
        print(f"  Réponses justes        {100 * m['justes'] / n:5.1f} % ({m['justes']}/{m['n']})")
        print(f"  Réponses à côté        {100 * m['cote'] / n:5.1f} % ({m['cote']}/{m['n']})")
        print(f"  Réponses manquées      {100 * m['manquees'] / n:5.1f} % ({m['manquees']}/{m['n']})")
        print(f"  1re source correcte    {100 * m['src1'] / n:5.1f} % ({m['src1']}/{m['n']})")
        print(f"  « Je ne sais pas » OK  {100 * m['abst'] / a:5.1f} % ({m['abst']}/{m['n_abs']})")
        print(f"  Inventions             {m['inv']}/{m['n_abs']}")
        if m["n_piege"]:
            print(f"  Version archivée citée {m['arc']}/{m['n_piege']}")
    print("\nRecherche utilisée par le site :", " | ".join(sorted(recherche)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
