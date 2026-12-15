"""Moteur RAG de Labguard : lecture des PDF, recherche, réponse sourcée.

Deux modes :
- mode « Claude » si une clé API Anthropic est configurée : Claude rédige la
  réponse à partir des seuls passages trouvés, avec citations.
- mode « hors ligne » sinon : le moteur renvoie les phrases les plus pertinentes
  des documents, telles quelles, avec leur source.

Dans les deux modes, si l'information n'est pas dans les documents, la réponse
le dit clairement.
"""
from __future__ import annotations

import io
import math
import os
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

PAS_TROUVE = "Je ne trouve pas l'information dans les documents du laboratoire."

# --------------------------------------------------------------------------
# Normalisation du texte (français)
# --------------------------------------------------------------------------
STOPWORDS = set("""
a au aux avec ce ces cette dans de des du elle en et est etre il ils je la le les leur lui ma mais me
meme mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sont sur ta te tes toi
ton tu un une vos votre vous c d j l m n s t y ete etait sont sera si plus moins tres alors donc car
quel quelle quels quelles quoi comment combien quand ou est-ce ca cela ceci peut peuvent puis-je
pouvons faut doit dois faire fait encore toujours deja apres avant tout tous toute toutes
""".split())

# Mots de la question qui ne désignent pas un contenu (on ne les exige pas dans les documents)
MOTS_QUESTION = set("""
conforme conformes conformite possible possibles accepte acceptee acceptable autorise ok
demander demande ajouter ajout rajouter analyse analyses parametre parametres recu recue
recus prise sang prelevement prelevements tube tubes jour jours heure heures h il y a
echantillon echantillons patient faire realiser doser dosage type labo laboratoire
utiliser utilise savoir veux voudrais question bon bonne temps combien delai delais
acheminer acheminement envoyer envoi garder conserver stocker attendre rendre refuser
accepter accepte quoi doit faut correct correcte normal valable valide ok bien
""".split())

SYNONYMES = {
    "biomoleculaire": ["moleculaire", "pcr"],
    "biologie moleculaire": ["pcr"],
    "pcr": ["moleculaire"],
    "heparine": ["heparine", "vert"],
    "vert": ["heparine"],
    "violet": ["edta"],
    "mauve": ["edta", "violet"],
    "edta": ["violet"],
    "citrate": ["bleu"],
    "bleu": ["citrate"],
    "gris": ["fluorure"],
    "fluore": ["fluorure"],
    "prise de sang": ["prelevement"],
    "rajouter": ["ajout"],
    "ajouter": ["ajout"],
    "k": ["potassium"],
    "k+": ["potassium"],
    "crp": ["crp"],
    "nfs": ["nfs"],
    "hemogramme": ["nfs"],
    "coag": ["hemostase"],
    "coagulation": ["hemostase"],
    "glycemie": ["glucose"],
    "sucre": ["glucose"],
    "inr": ["tp"],
}


def sans_accents(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def racine(mot: str) -> str:
    """Racinisation très simple (suffixes courants du français)."""
    for suf in ("issements", "issement", "ations", "ation", "ements", "ement", "ments", "ment",
                "euses", "euse", "eaux", "aux", "ees", "ee", "es", "s", "e"):
        if len(mot) > len(suf) + 3 and mot.endswith(suf):
            return mot[: -len(suf)]
    return mot


def mots(texte: str) -> list[str]:
    t = sans_accents(texte.lower()).replace("’", "'")
    return re.findall(r"[a-z0-9]+(?:\+)?", t)


def termes(texte: str, avec_synonymes: bool = False) -> list[str]:
    bruts = [m for m in mots(texte) if m not in STOPWORDS]
    if avec_synonymes:
        norm = " ".join(mots(texte))
        extra = []
        for cle, syns in SYNONYMES.items():
            if re.search(rf"\b{re.escape(cle)}\b", norm):
                extra.extend(syns)
        bruts += extra
    return [racine(m) for m in bruts]


# --------------------------------------------------------------------------
# Lecture et découpage des documents
# --------------------------------------------------------------------------
@dataclass
class Passage:
    doc: str          # code du document (nom du fichier)
    titre: str        # titre du document
    section: str      # titre de la section
    page: int
    texte: str
    phrases: list[str] = field(default_factory=list)

    @property
    def source(self) -> str:
        return f"{self.doc} – {self.titre}, p. {self.page}, § {self.section}"


TITRE_SECTION = re.compile(r"^\d+\.\s+\S")


def lire_pdf(source: Path | bytes, code: str | None = None) -> list[Passage]:
    """Découpe un PDF en passages : une section par titre numéroté (« 1. Objet »).

    Un PDF sans titres numérotés est découpé par page, pour que tout document
    ajouté par l'admin soit cherchable.
    """
    if isinstance(source, (bytes, bytearray)):
        reader = PdfReader(io.BytesIO(source))
        code = code or "document"
    else:
        reader = PdfReader(str(source))
        code = code or source.stem
    titre = (reader.metadata.title if reader.metadata and reader.metadata.title else code)
    titre = re.sub(rf"^{re.escape(code)}\s*", "", str(titre)).strip(" –-") or code
    entete = sans_accents(f"{code} – {titre}")
    passages: list[Passage] = []
    courant: Passage | None = None
    for num, page in enumerate(reader.pages, start=1):
        for ligne in (page.extract_text() or "").splitlines():
            ligne = ligne.strip()
            if not ligne or ligne.startswith("DOCUMENT FICTIF") or ligne.startswith("Version "):
                continue
            if TITRE_SECTION.match(ligne) and len(ligne) < 90 and not ligne.endswith("."):
                courant = Passage(code, titre, ligne, num, "")
                passages.append(courant)
                continue
            if courant is None and (ligne.startswith(code) or sans_accents(ligne) in entete):
                continue  # en-tête du document (code et titre), déjà connu
            if courant is None or (courant.section.startswith("Page ") and courant.page != num):
                courant = Passage(code, titre, f"Page {num}", num, "")
                passages.append(courant)
            courant.texte += ("\n" if courant.texte else "") + ligne
    passages = [p for p in passages if p.texte.strip()]
    for p in passages:
        p.phrases = decouper_phrases(p.texte)
    return passages


def decouper_phrases(texte: str) -> list[str]:
    """Recolle les lignes coupées par le PDF puis découpe en paragraphes/phrases."""
    paragraphes, buf = [], ""
    for ligne in texte.splitlines():
        if buf and buf.endswith(".") and ligne[:1].isupper():
            paragraphes.append(buf)
            buf = ligne
        else:
            buf = f"{buf} {ligne}".strip()
    if buf:
        paragraphes.append(buf)
    return paragraphes


# --------------------------------------------------------------------------
# Index BM25
# --------------------------------------------------------------------------
class Index:
    def __init__(self, source: Path | list[Passage]):
        """source : un dossier de PDF, ou une liste de passages déjà lus."""
        if isinstance(source, Path):
            self.passages: list[Passage] = []
            for pdf in sorted(source.glob("*.pdf")):
                self.passages.extend(lire_pdf(pdf))
        else:
            self.passages = list(source)
        self.docs_termes = [termes(f"{p.titre} {p.section} {p.texte}") for p in self.passages]
        self.vocab = set(t for d in self.docs_termes for t in d)
        n = len(self.docs_termes)
        df = Counter(t for d in self.docs_termes for t in set(d))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.avgdl = sum(len(d) for d in self.docs_termes) / max(n, 1)
        self.tf = [Counter(d) for d in self.docs_termes]

    def score(self, q: list[str], i: int, k1=1.4, b=0.75) -> float:
        tf, dl, s = self.tf[i], len(self.docs_termes[i]), 0.0
        for t in set(q):
            if t in tf:
                f = tf[t]
                s += self.idf[t] * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avgdl))
        return s

    def chercher(self, question: str, k: int = 4) -> list[tuple[float, Passage]]:
        q = termes(question, avec_synonymes=True)
        res = sorted(((self.score(q, i), p) for i, p in enumerate(self.passages)),
                     key=lambda x: -x[0])
        return [(s, p) for s, p in res[:k] if s > 0]

    def document(self, code: str) -> list[Passage]:
        return [p for p in self.passages if p.doc == code]

    def termes_inconnus(self, question: str) -> list[str]:
        """Mots de contenu de la question absents de tous les documents."""
        inconnus = []
        for m in mots(question):
            if m in STOPWORDS or m in MOTS_QUESTION or m.isdigit() or len(m) < 3:
                continue
            if racine(m) not in self.vocab:
                inconnus.append(m)
        return inconnus


# --------------------------------------------------------------------------
# Réponse
# --------------------------------------------------------------------------
def score_phrase(phrase: str, p: Passage, q: set[str], idf: dict) -> float:
    """Pertinence d'une phrase : ses propres mots + (moins) le titre de sa section."""
    t = set(termes(phrase))
    ctx = set(termes(f"{p.titre} {p.section}")) - t
    return sum(idf.get(x, 0) for x in q & t) + 0.5 * sum(idf.get(x, 0) for x in q & ctx)


DUREE_Q = re.compile(r"delai|combien de temps|stabilit|conserv|jours?\b|heures?\b|encore", re.I)
DUREE_P = re.compile(r"\d+\s*(heures?|jours?|minutes?|h\b)", re.I)


def couverture(index: Index, question: str, p: Passage) -> float:
    """Part (pondérée) des mots de contenu de la question présents dans le passage."""
    t_passage = set(termes(f"{p.titre} {p.section} {p.texte}"))
    total = couvert = 0.0
    for m in set(mots(question)):
        if m in STOPWORDS or m in MOTS_QUESTION or m.isdigit() or len(m) < 2:
            continue
        alts = {racine(m)} | {racine(x) for x in SYNONYMES.get(m, [])}
        poids = max(index.idf.get(a, 0) for a in alts) or 1.0
        total += poids
        if alts & t_passage:
            couvert += poids
    return couvert / total if total else 1.0


def _absent(mode: str, detail: str = "") -> dict:
    return {"trouve": False, "verdict": "Information absente", "couleur": "y",
            "reponse": PAS_TROUVE + detail, "sources": [], "mode": mode}


def _source(num: int, p: Passage, surligner: list[str]) -> dict:
    return {"num": num, "doc": p.doc, "titre": p.titre, "section": p.section,
            "page": p.page, "surligner": surligner, "libelle": p.source}


def repondre_hors_ligne(index: Index, question: str) -> dict:
    inconnus = index.termes_inconnus(question)
    resultats = index.chercher(question)
    if inconnus or not resultats:
        detail = f" Termes introuvables : {', '.join(inconnus)}." if inconnus else ""
        return _absent("hors ligne", detail)

    q = set(termes(question, avec_synonymes=True))
    duree = bool(DUREE_Q.search(sans_accents(question.lower())))
    candidats = []
    for s, p in resultats:
        for ph in p.phrases:
            sc = score_phrase(ph, p, q, index.idf) + 0.15 * s
            if duree and DUREE_P.search(ph):
                sc *= 1.5  # question sur un délai : privilégier les phrases qui en donnent un
            candidats.append((sc, ph, p))
    candidats.sort(key=lambda x: -x[0])
    meilleur = candidats[0][0] if candidats else 0
    # Couverture : les mots importants de la question doivent se retrouver dans la section
    # d'où vient la meilleure phrase (sinon on répondrait à côté de la question).
    if couverture(index, question, candidats[0][2]) < 0.6:
        return _absent("hors ligne")
    # Seuil : la meilleure phrase doit couvrir une part suffisante de la question
    poids_question = sum(index.idf.get(x, 0) for x in q if x in index.vocab) or 1
    if meilleur / poids_question < 0.25:
        return _absent("hors ligne")

    retenus = [c for c in candidats if c[0] >= 0.6 * meilleur][:3]
    # Une source numérotée par section ; ses phrases retenues seront surlignées
    nums: dict[int, int] = {}
    sources: list[dict] = []
    lignes, extraits = [], []
    for _, ph, p in retenus:
        if id(p) not in nums:
            nums[id(p)] = len(sources) + 1
            sources.append(_source(nums[id(p)], p, []))
        n = nums[id(p)]
        sources[n - 1]["surligner"].append(ph)
        lignes.append(f"« {ph} » [{n}]")
        extraits.append({"texte": ph, "source": p.source})
    return {
        "trouve": True,
        "verdict": "Extraits des documents",
        "couleur": "n",
        "reponse": "\n".join(lignes),
        "extraits": extraits,
        "sources": sources,
        "mode": "hors ligne",
    }


VERDICTS = {
    "Conforme": "g", "Non conforme": "r", "Ajout possible": "g", "Ajout refusé": "r",
    "Autorisé": "g", "Interdit": "r", "À vérifier": "y", "Information absente": "y",
}

SYSTEM = f"""Tu es Labguard, l'assistant pré-analytique d'un laboratoire de biologie médicale.
Tu réponds en français, de façon courte et claire, au personnel du laboratoire.

Format obligatoire :
- Première ligne : uniquement un verdict parmi : {", ".join(VERDICTS)}.
- Lignes suivantes : l'explication en 1 à 3 phrases courtes.

Règles strictes :
- Utilise UNIQUEMENT les passages fournis entre balises <passage>. N'utilise jamais tes connaissances générales.
- Après chaque affirmation, cite la source entre crochets avec le numéro du passage, par exemple [2].
- Si les passages ne contiennent pas la réponse, ou seulement une partie : verdict « Information absente »,
  puis exactement « {PAS_TROUVE} » et une phrase sur ce qui manque. N'invente rien, ne devine pas.
- Si la question est ambiguë (ex. tube ou température non précisés) : verdict « À vérifier », dis quelle
  information manque et donne la réponse pour chaque cas présent dans les passages.
"""


def _phrases_citees(texte: str, n: int, p: Passage) -> list[str]:
    """Phrases du passage n les plus proches des phrases de la réponse qui le citent."""
    choisies = []
    for phrase_rep in re.split(r"(?<=[.!?])\s+|\n", texte):
        if f"[{n}]" not in phrase_rep:
            continue
        t = set(termes(phrase_rep))
        best = max(p.phrases, key=lambda ph: len(t & set(termes(ph))), default=None)
        if best and best not in choisies and t & set(termes(best)):
            choisies.append(best)
    return choisies


def repondre_claude(index: Index, question: str) -> dict:
    import anthropic

    resultats = index.chercher(question, k=6)
    if not resultats:
        return _absent("Claude")
    contexte = "\n\n".join(
        f'<passage numero="{i}" source="{p.source}">\n{p.texte}\n</passage>'
        for i, (_, p) in enumerate(resultats, start=1)
    )
    client = anthropic.Anthropic()
    msg = client.beta.messages.create(
        model=os.environ.get("LABGUARD_MODEL", "claude-opus-5-5"),
        max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"{contexte}\n\nQuestion : {question}"}],
    )
    if msg.stop_reason == "refusal":
        return {**_absent("Claude"), "verdict": "Non traité",
                "reponse": "La question n'a pas pu être traitée."}
    texte = "".join(b.text for b in msg.content if b.type == "text").strip()

    # Verdict = première ligne si elle fait partie de la liste
    premiere, _, reste = texte.partition("\n")
    cle = premiere.strip(" *.:«»").strip()
    verdict = next((v for v in VERDICTS if v.lower() == cle.lower()), None)
    corps = reste.strip() if verdict else texte
    trouve = PAS_TROUVE[:30] not in corps and verdict != "Information absente"
    if not trouve:
        verdict = "Information absente"
    verdict = verdict or "Réponse"

    # Renumérote les passages cités 1, 2, 3… dans l'ordre d'apparition
    ordre = []
    for m in re.findall(r"\[(\d+)\]", corps):
        k = int(m)
        if 0 < k <= len(resultats) and k not in ordre:
            ordre.append(k)
    nouveau = {k: i for i, k in enumerate(ordre, start=1)}
    corps = re.sub(r"\[(\d+)\]", lambda m: f"[{nouveau[int(m.group(1))]}]" if int(m.group(1)) in nouveau else "", corps)
    sources = [_source(nouveau[k], resultats[k - 1][1],
                       _phrases_citees(corps, nouveau[k], resultats[k - 1][1])) for k in ordre]
    return {"trouve": trouve, "verdict": verdict, "couleur": VERDICTS.get(verdict, "n"),
            "reponse": corps, "sources": sources if trouve else [], "mode": "Claude"}


def claude_disponible() -> bool:
    if os.environ.get("LABGUARD_OFFLINE"):
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
                or os.environ.get("ANTHROPIC_PROFILE")
                or (Path.home() / ".config" / "anthropic").exists())


def repondre(index: Index, question: str) -> dict:
    if claude_disponible():
        try:
            return repondre_claude(index, question)
        except Exception as e:  # repli sur le mode hors ligne si l'API échoue
            r = repondre_hors_ligne(index, question)
            r["avertissement"] = f"Claude indisponible ({type(e).__name__}), réponse en mode hors ligne."
            return r
    return repondre_hors_ligne(index, question)
