"""Évaluation automatique de Labguard (inspirée de Ragas).

Mesure, sur le jeu de questions d'eval_questions.py :

Recherche (questions dont la réponse existe)
- Top 1 / Top 3 : le bon passage est-il classé 1er / dans les 3 premiers ?
- MRR : rang moyen du bon passage (1 = toujours 1er ; 0,5 = en moyenne 2e).

Réponse (mode hors ligne, sans clé API)
- Réponses justes : l'info existe, le chatbot répond et le fait clé est dans la réponse.
- Réponses à côté : le chatbot répond, mais sans le fait clé.
- Réponses manquées : l'info existe, mais le chatbot dit ne pas la trouver.
- « Je ne sais pas » corrects : l'info n'existe pas et le chatbot le dit.
- Inventions : l'info n'existe pas mais le chatbot affiche quand même une réponse.
- Fidélité aux sources : part des extraits affichés qui sont mot pour mot dans les PDF.

Usage :
    python evaluation.py                 # mode de recherche par défaut
    python evaluation.py --comparer      # compare bm25 / hybride / hybride+rerank
    python evaluation.py --detail        # affiche chaque question
    python evaluation.py --controle      # jeu de contrôle seul (--tout : les deux)
    python evaluation.py --corpus        # corpus de 100 PDF (corpus/pdf) : jeu d'origine
                                         # + questions sur les nouveaux documents
"""
from __future__ import annotations

import sys
from pathlib import Path

from eval_questions import CONTROLE, QUESTIONS
from rag import MODES_RECHERCHE, Index, repondre_hors_ligne, sans_accents

DOCS = Path(__file__).parent / "docs"
CORPUS = Path(__file__).parent / "corpus" / "pdf"     # 100 PDF fictifs (corpus/generer_corpus.py)


def _norm(s: str) -> str:
    return " ".join(sans_accents(s.lower()).replace("’", "'").split())


def _bon(p, attendu) -> bool:
    """attendu : (doc, début de section) ou liste de sources acceptables."""
    if isinstance(attendu, list):
        return any(_bon(p, a) for a in attendu)
    doc, section = attendu
    return p.doc == doc and p.section.startswith(section)


class _Source:  # passage minimal (doc, section) pour juger une source affichée
    def __init__(self, doc, section):
        self.doc, self.section = doc, section


def juger(item: dict, r: dict) -> dict:
    """Juge une réponse du chatbot (dict renvoyé par /api/ask) pour une question de test.

    etat : OK, À CÔTÉ, MANQUÉE (l'info existe) ; ABSTENTION OK, INVENTION (elle n'existe pas).
    """
    sources = r.get("sources", [])
    res = {"archive": any(s["doc"].startswith("LG-ARC-") for s in sources),
           "source1": None}
    if item["attendu"] is None:
        res["etat"] = "ABSTENTION OK" if not r.get("trouve") else "INVENTION"
        return res
    res["source1"] = bool(sources) and _bon(_Source(sources[0]["doc"], sources[0]["section"]), item["attendu"])
    if not r.get("trouve"):
        res["etat"] = "MANQUÉE"
    elif _norm(item["fait"]) in _norm(r.get("reponse", "")):
        res["etat"] = "OK"
    else:
        res["etat"] = "À CÔTÉ"
    return res


def evaluer(index: Index, mode: str, detail: bool = False, questions=QUESTIONS) -> dict:
    textes = [_norm(p.texte) for p in index.passages]
    m = dict(top1=0, top3=0, rr=0.0, n_rep=0, justes=0, cote=0, manquees=0,
             n_abs=0, abstentions=0, inventions=0, extraits=0, fideles=0,
             n_piege=0, archives=0)
    for item in questions:
        q, attendu = item["q"], item["attendu"]
        r = repondre_hors_ligne(index, q, mode=mode)
        if item.get("piege"):
            m["n_piege"] += 1
            m["archives"] += any(x["doc"].startswith("LG-ARC-") for x in r.get("sources", []))
        for e in r.get("extraits", []):
            m["extraits"] += 1
            m["fideles"] += any(_norm(e["texte"]) in t for t in textes)
        if attendu is None:
            m["n_abs"] += 1
            ok = not r["trouve"]
            m["abstentions"] += ok
            m["inventions"] += not ok
            etat = "OK  " if ok else "INVENTE"
        else:
            m["n_rep"] += 1
            res = index.chercher(q, k=6, mode=mode)
            rang = next((i for i, (_, p) in enumerate(res, 1) if _bon(p, attendu)), None)
            if rang:
                m["top1"] += rang == 1
                m["top3"] += rang <= 3
                m["rr"] += 1 / rang
            if not r["trouve"]:
                m["manquees"] += 1
                etat = "MANQUÉE"
            elif _norm(item["fait"]) in _norm(r["reponse"]):
                m["justes"] += 1
                etat = "OK  "
            else:
                m["cote"] += 1
                etat = "À CÔTÉ"
            etat += f" (rang {rang or '-'})"
        if detail:
            print(f"  {etat:<16} {q}")
            if etat.startswith(("À CÔTÉ", "INVENTE")):
                for e in r.get("extraits", []):
                    print(f"{'':20}↳ {e['texte'][:110]}")
    return m


def afficher(mode: str, m: dict) -> None:
    n, a = m["n_rep"], m["n_abs"]
    pct = lambda x, d: f"{100 * x / d:5.1f} %" if d else "  -  "
    print(f"\n=== Recherche : {mode} ===")
    print(f"  Top 1                   {pct(m['top1'], n)}   ({m['top1']}/{n})")
    print(f"  Top 3                   {pct(m['top3'], n)}   ({m['top3']}/{n})")
    print(f"  MRR                     {m['rr'] / n:6.3f}")
    print(f"  Réponses justes         {pct(m['justes'], n)}   ({m['justes']}/{n})")
    print(f"  Réponses à côté         {pct(m['cote'], n)}   ({m['cote']}/{n})")
    print(f"  Réponses manquées       {pct(m['manquees'], n)}   ({m['manquees']}/{n})")
    print(f"  « Je ne sais pas » OK   {pct(m['abstentions'], a)}   ({m['abstentions']}/{a})")
    print(f"  Inventions              {pct(m['inventions'], a)}   ({m['inventions']}/{a})")
    print(f"  Fidélité aux sources    {pct(m['fideles'], m['extraits'])}")
    if m["n_piege"]:
        print(f"  Cite une version archivée {m['archives']}/{m['n_piege']} questions piège")


def _jeux_corpus() -> dict:
    sys.path.insert(0, str(CORPUS.parent))
    from questions_corpus import ANCIENNES_SOURCES_EN_PLUS, QUESTIONS_CORPUS

    def elargir(questions):
        res = []
        for item in questions:
            extra = ANCIENNES_SOURCES_EN_PLUS.get(item["q"])
            if extra and item["attendu"] is not None:
                item = {**item, "attendu": [item["attendu"], *extra]}
            res.append(item)
        return res
    return {"principal (100 docs)": elargir(QUESTIONS), "contrôle (100 docs)": elargir(CONTROLE),
            "nouveaux documents": QUESTIONS_CORPUS}


def main(argv: list[str]) -> int:
    corpus = "--corpus" in argv
    index = Index(CORPUS if corpus else DOCS)
    detail = "--detail" in argv
    modes = MODES_RECHERCHE if "--comparer" in argv else [None]
    if corpus:
        jeux = _jeux_corpus()
        for nom_jeu, questions in jeux.items():
            print(f"\n##### Jeu {nom_jeu} : {len(questions)} questions "
                  f"({sum(1 for x in questions if x['attendu'] is None)} sans réponse dans les documents)")
            for mode in modes:
                nom = mode or index.mode
                if detail:
                    print(f"\n--- {nom} ---")
                afficher(nom, evaluer(index, nom, detail, questions))
        return 0
    jeux = {"principal": QUESTIONS, "contrôle": CONTROLE}
    if "--controle" not in argv and "--tout" not in argv:
        del jeux["contrôle"]
    if "--controle" in argv:
        del jeux["principal"]
    for nom_jeu, questions in jeux.items():
        print(f"\n##### Jeu {nom_jeu} : {len(questions)} questions "
              f"({sum(1 for x in questions if x['attendu'] is None)} sans réponse dans les documents)")
        for mode in modes:
            nom = mode or index.mode
            if detail:
                print(f"\n--- {nom} ---")
            afficher(nom, evaluer(index, nom, detail, questions))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
