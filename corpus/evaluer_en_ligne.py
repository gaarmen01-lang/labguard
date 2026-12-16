"""Évalue le site EN LIGNE avec les questions de test (jeu d'origine + corpus de 100 PDF).

Sert à mesurer une configuration qu'on ne peut pas reproduire en local, par exemple
la recherche Voyage AI (clé VOYAGE_API_KEY définie seulement dans Vercel).
Utilise /api/evaluation : le site se pose lui-même les questions, par tranches de 20.
On peut aussi ouvrir ces adresses dans un navigateur, par exemple :
    https://armeng-labguard.vercel.app/api/evaluation?jeu=nouveaux&debut=0

Usage : python corpus/evaluer_en_ligne.py https://armeng-labguard.vercel.app [--detail]
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from collections import Counter


def lire(url: str) -> dict:
    for essai in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except Exception:
            if essai == 2:
                raise
            time.sleep(5)
    return {}


def main(argv: list[str]) -> int:
    base = argv[0].rstrip("/")
    detail = "--detail" in argv
    print("État :", lire(f"{base}/api/etat"))
    for jeu in ("principal", "controle", "nouveaux"):
        total, debut, res = Counter(), 0, []
        while debut is not None:
            d = lire(f"{base}/api/evaluation?jeu={jeu}&debut={debut}&n=20")
            total.update(d["bilan"])
            res += d["resultats"]
            debut = d["suivant"]
        avec = sum(total[e] for e in ("OK", "À CÔTÉ", "MANQUÉE")) or 1
        sans = sum(total[e] for e in ("ABSTENTION OK", "INVENTION")) or 1
        print(f"\n##### {jeu} : {avec} questions avec réponse, {sans} sans")
        print(f"  Réponses justes      {100 * total['OK'] / avec:5.1f} %")
        print(f"  À côté / manquées    {total['À CÔTÉ']} / {total['MANQUÉE']}")
        print(f"  1re source correcte  {100 * total['source1 correcte'] / avec:5.1f} %")
        print(f"  Inventions           {total['INVENTION']}/{sans}")
        print(f"  Archive citée        {total['archive citée']}")
        print(f"  Sans Voyage (repli)  {total['sans Voyage (repli)']}")
        if detail:
            for x in res:
                print(f"    {x['etat']:<14} {x['q']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
