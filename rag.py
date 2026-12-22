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

MODES_RECHERCHE = ["bm25", "hybride", "hybride+rerank"]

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
    "rajout": ["ajout"],
    "frigo": ["refrigerer"],
    "refrigerateur": ["refrigerer"],
    "plaquettes": ["plaquettaire", "thrombopenie"],
    "centrifuger": ["centrifugation"],
    "bebe": ["enfant", "nouveau"],
    "nourrisson": ["enfant", "nouveau"],
    "drogue": ["stupefiants"],
    "drogues": ["stupefiants"],
    "ouvert": ["debouche"],
    "ouverte": ["debouche"],
    "boire": ["ingestion"],
    "lendemain": ["24 heures"],
}

# Mots courants de la langue (verbes, temps, quantités) : s'ils sont absents des
# documents, ce n'est pas une raison de répondre « je ne trouve pas ».
# Un mot technique absent (ex. « procalcitonine ») bloque toujours la réponse.
MOTS_COURANTS = set("""
peux peut pouvez pourrait pourrais puis passe passer passent mettre met mets mis garder garde gardent
rendre rend rendu rendus jeter jette jete tenir tient tiennent remplir rempli remplie retourner
retourne voyager voyage aller va vont venir vient voir dire donner donne prendre prend pris laisser
laisse recevoir reçoit arriver arrive rester reste trouver trouve doser dose dosee mesurer mesure
envoie envoye utiliser sert servir changer marche hier aujourd aujourdhui demain veille matin soir nuit
jusqu plein pleine vide permis permise accepter refuse temps max maximum maxi minimum mini limite bout fin debut plus moins trop assez beaucoup peu basse basses
bas haut haute hautes eleve elevee eleves elevees gros grosse petit petite quelqu quelque chose
truc fois ok okay oui non vrai faux bien mal mauvais mauvaise bonne pareil meme comme sinon
lendemain surlendemain impact effet effets consequence influence apres coup
""".split())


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


COMPOSES = re.compile(r"\b(?:vitamines?|facteurs?|hepatites?|anti)\s+[a-z0-9]{1,4}\b")


def _trigrammes(mot: str) -> set[str]:
    m = f"#{mot}#"
    return {m[i:i + 3] for i in range(len(m) - 2)}


def _prefixe_commun(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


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
# Recherche « par sens » (vecteurs)
# --------------------------------------------------------------------------
class VecteursLocaux:
    """Vecteurs de fragments de mots (3 à 5 lettres), sans modèle ni service externe.

    Rapproche les formes d'un même mot (« centrifuger » / « centrifugation »,
    « plaquettes » / « plaquettaire ») et tolère les fautes de frappe. Ce n'est
    pas une vraie compréhension du sens : pour cela, voir VecteursVoyage.
    """
    nom = "fragments de mots (local)"

    def __init__(self, textes: list[str]):
        sacs = [self._fragments(t) for t in textes]
        n = len(sacs)
        df = Counter(g for sac in sacs for g in sac)
        self.idf = {g: math.log((1 + n) / (1 + c)) + 1 for g, c in df.items()}
        self.vecs = [self._vecteur(sac) for sac in sacs]

    @staticmethod
    def _fragments(texte: str) -> Counter:
        sac: Counter = Counter()
        for m in mots(texte):
            if m in STOPWORDS:
                continue
            m = f" {m} "
            for n in (3, 4, 5):
                sac.update(m[i:i + n] for i in range(max(len(m) - n + 1, 1)))
        return sac

    def _vecteur(self, sac: Counter) -> dict[str, float]:
        v = {g: (1 + math.log(c)) * self.idf.get(g, 0) for g, c in sac.items()}
        norme = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {g: x / norme for g, x in v.items() if x}

    def similarites(self, question: str) -> list[float]:
        q = self._vecteur(self._fragments(question))
        return [sum(x * v.get(g, 0.0) for g, x in q.items()) for v in self.vecs]


class VoyageIncomplet(Exception):
    """Tous les passages n'ont pas encore leur vecteur (limite de débit, délai dépassé…)."""

    def __init__(self, faits: int, total: int, cause: str):
        super().__init__(f"{faits}/{total} ({cause})")
        self.faits, self.total, self.cause = faits, total, cause


class VecteursVoyage:
    """Vrais vecteurs sémantiques (embeddings) via l'API Voyage AI, si Voyage est activé (voyage_disponible).

    Les vecteurs des passages sont gardés en cache (clé : modèle + empreinte du texte).
    Le cache peut être sauvegardé (exporter) puis rechargé (charger) au démarrage
    suivant : le site ne recalcule alors que les passages nouveaux ou modifiés.
    Le calcul s'arrête au bout de BUDGET secondes ou à la première erreur (ex. limite
    de débit) ; les vecteurs déjà obtenus sont gardés et le calcul reprend plus tard.
    """
    nom = "Voyage AI"
    BUDGET = 15.0
    _cache: dict[str, list[float]] = {}
    modifie = False  # des vecteurs ont été calculés depuis le dernier export

    def __init__(self, textes: list[str]):
        import hashlib
        import time

        modele = _modele_voyage()
        cles = [f"{modele}:{hashlib.sha1(t.encode()).hexdigest()}" for t in textes]
        manquants = [(c, t) for c, t in dict(zip(cles, textes)).items() if c not in self._cache]
        debut = time.time()
        for i in range(0, len(manquants), 64):
            if time.time() - debut > self.BUDGET:
                raise VoyageIncomplet(len(set(cles)) - len(manquants) + i, len(set(cles)), "temps écoulé")
            lot = manquants[i:i + 64]
            try:
                vecs = _voyage("embeddings", {"input": [t for _, t in lot], "input_type": "document",
                                              "model": modele})
            except Exception as e:
                raise VoyageIncomplet(len(set(cles)) - len(manquants) + i, len(set(cles)),
                                      _cause(e)) from e
            for (c, _), v in zip(lot, vecs):
                VecteursVoyage._cache[c] = v
            VecteursVoyage.modifie = True
        self.vecs = [self._cache[c] for c in cles]

    _requetes: dict[str, list[float]] = {}  # vecteurs des questions déjà posées

    def similarites(self, question: str) -> list[float]:
        cle = f"{_modele_voyage()}:{question}"
        if cle not in self._requetes:
            self.prechauffer([question])
        q = self._requetes[cle]
        return [sum(a * b for a, b in zip(q, v)) for v in self.vecs]

    @classmethod
    def prechauffer(cls, questions: list[str]) -> None:
        """Calcule en UN appel les vecteurs de plusieurs questions (utile pour l'évaluation)."""
        modele = _modele_voyage()
        manquantes = [q for q in dict.fromkeys(questions) if f"{modele}:{q}" not in cls._requetes]
        for i in range(0, len(manquantes), 128):
            lot = manquantes[i:i + 128]
            vecs = _voyage("embeddings", {"input": lot, "input_type": "query", "model": modele})
            for q, v in zip(lot, vecs):
                cls._requetes[f"{modele}:{q}"] = v
        if len(cls._requetes) > 5000:  # borne la mémoire
            cls._requetes.clear()

    # ---- sauvegarde compacte du cache (demi-précision, base64) ----
    @classmethod
    def exporter(cls) -> bytes:
        import base64
        import json
        import struct
        data = {c: base64.b64encode(struct.pack(f"<{len(v)}e", *v)).decode() for c, v in cls._cache.items()}
        cls.modifie = False
        return json.dumps({"format": 1, "vecteurs": data}).encode()

    @classmethod
    def charger(cls, contenu: bytes) -> int:
        import base64
        import json
        import struct
        data = json.loads(contenu).get("vecteurs", {})
        for c, b in data.items():
            raw = base64.b64decode(b)
            cls._cache.setdefault(c, list(struct.unpack(f"<{len(raw) // 2}e", raw)))
        return len(data)


def _cause(e: Exception) -> str:
    code = getattr(e, "code", None)
    if code == 429:
        return "limite de débit Voyage atteinte"
    if code in (401, 403):
        return "clé Voyage refusée"
    return type(e).__name__


def voyage_disponible() -> bool:
    """Voyage AI n'est utilisé que s'il est activé explicitement (LABGUARD_VOYAGE=oui) ET qu'une clé
    existe. Retiré le 22/12/2026 à la demande d'Armen : sur nos 154 questions de test, il classait
    mieux (1re source 68 % contre 60 %) sans donner plus de bonnes réponses (85 % contre 84 %).
    Désactivé, aucun texte n'est envoyé à Voyage / MongoDB, même si VOYAGE_API_KEY reste définie."""
    return (os.environ.get("LABGUARD_VOYAGE", "").lower() in ("1", "oui", "true")
            and bool(os.environ.get("VOYAGE_API_KEY")))


def _modele_voyage() -> str:
    return os.environ.get("LABGUARD_VOYAGE_MODELE", "voyage-4")


# Depuis le rachat par MongoDB, les nouvelles clés se créent dans MongoDB Atlas et
# s'utilisent sur ai.mongodb.com ; les anciennes clés Voyage sur api.voyageai.com.
# LABGUARD_VOYAGE_URL force l'adresse (ex. https://eu.ai.mongodb.com/v1 pour une clé Europe).
_VOYAGE_URLS = ["https://ai.mongodb.com/v1", "https://api.voyageai.com/v1"]


# Pendant une évaluation, mieux vaut attendre la fin de la limite de débit Voyage que
# passer en repli : sinon le test ne mesure pas Voyage. 0 = ne jamais attendre (site normal).
_ATTENTE_429 = {"jusqu_a": 0.0}


def attendre_limite_voyage(jusqu_a: float) -> None:
    """Jusqu'à cette heure (time.time()), un refus 429 de Voyage est réessayé après une pause."""
    _ATTENTE_429["jusqu_a"] = jusqu_a


def _pause_429(e) -> float:
    try:
        return min(max(float(e.headers.get("Retry-After") or 20), 1.0), 30.0)
    except (AttributeError, TypeError, ValueError):
        return 20.0


def _voyage(route: str, corps: dict):
    """Appel minimal à l'API Voyage (sans dépendance). Lève une exception en cas d'échec."""
    import json
    import time
    import urllib.error
    import urllib.request

    urls = [os.environ["LABGUARD_VOYAGE_URL"]] if os.environ.get("LABGUARD_VOYAGE_URL") else _VOYAGE_URLS
    n = 0
    while True:
        base = urls[n]
        req = urllib.request.Request(
            f"{base.rstrip('/')}/{route}", data=json.dumps(corps).encode(),
            headers={"Authorization": f"Bearer {os.environ['VOYAGE_API_KEY']}",
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)["data"]
            break
        except urllib.error.HTTPError as e:
            if e.code in (401, 403) and n + 1 < len(urls):
                n += 1  # clé refusée ici : essayer l'autre adresse
                continue
            pause = _pause_429(e) if e.code == 429 else 0.0
            if pause and time.time() + pause < _ATTENTE_429["jusqu_a"]:
                time.sleep(pause)  # limite de débit : patienter puis réessayer (évaluation)
                continue
            raise
    if len(urls) > 1 and base != urls[0]:
        _VOYAGE_URLS.reverse()  # retenir l'adresse qui marche pour les appels suivants
    if route == "embeddings":
        return [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]
    return data


def _fusion_rrf(classements: list[list[int]], k: int = 60) -> dict[int, float]:
    """Reciprocal Rank Fusion : additionne 1/(k + rang) de chaque classement."""
    scores: dict[int, float] = {}
    for classement in classements:
        for rang, i in enumerate(classement, start=1):
            scores[i] = scores.get(i, 0.0) + 1 / (k + rang)
    return scores


# --------------------------------------------------------------------------
# Index : BM25 (mots exacts) + vecteurs (formes proches / sens) + reranking
# --------------------------------------------------------------------------
ARCHIVE = re.compile(r"DOCUMENT ARCHIVE|ANNULEE? ET REMPLACEE?")


def est_archive(p: Passage) -> bool:
    return p.page == 1 and bool(ARCHIVE.search(sans_accents(f"{p.titre} {p.texte}").upper()))


class Index:
    def __init__(self, source: Path | list[Passage]):
        """source : un dossier de PDF, ou une liste de passages déjà lus."""
        if isinstance(source, Path):
            self.passages: list[Passage] = []
            for pdf in sorted(source.glob("*.pdf")):
                self.passages.extend(lire_pdf(pdf))
        else:
            self.passages = list(source)
        # Une version archivée (« DOCUMENT ARCHIVÉ », « annulé et remplacé ») ne doit jamais
        # servir de réponse : seule la version en vigueur s'applique.
        self.archives = {p.doc for p in self.passages if est_archive(p)}
        self.passages = [p for p in self.passages if p.doc not in self.archives]
        textes = [f"{p.titre} {p.section} {p.texte}" for p in self.passages]
        self.docs_termes = [termes(t) for t in textes]
        self.vocab = set(t for d in self.docs_termes for t in d)
        self.formes = set(m for t in textes for m in mots(t))  # mots tels qu'écrits (sans accents)
        self.textes_norm = [" ".join(mots(t)) for t in textes]
        n = len(self.docs_termes)
        df = Counter(t for d in self.docs_termes for t in set(d))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.avgdl = sum(len(d) for d in self.docs_termes) / max(n, 1)
        self.tf = [Counter(d) for d in self.docs_termes]
        # Par défaut : hybride + reranking si Voyage est activé (voir voyage_disponible).
        # Sinon BM25 seul : sur nos questions de test, les vecteurs locaux n'apportent
        # rien de plus (voir evaluation.py --comparer).
        defaut = "hybride+rerank" if voyage_disponible() else "bm25"
        self.mode = os.environ.get("LABGUARD_RECHERCHE", defaut)
        if self.mode not in MODES_RECHERCHE:
            self.mode = defaut
        self.vecteurs = VecteursLocaux(textes)
        self.avertissement = ""
        self.progression_voyage: tuple[int, int] | None = None  # (passages faits, total)
        self.repli = ""  # dernière recherche faite sans Voyage malgré la clé (et pourquoi)
        if voyage_disponible() and self.passages and self.mode != "bm25":
            try:
                self.vecteurs = VecteursVoyage(textes)
                self.progression_voyage = (len(set(textes)), len(set(textes)))
            except VoyageIncomplet as e:
                self.progression_voyage = (e.faits, e.total)
                self.avertissement = f"Voyage AI : vecteurs en cours de calcul ({e.faits}/{e.total}, {e.cause})"
            except Exception as e:
                self.avertissement = f"Voyage AI indisponible ({_cause(e)})"
            if self.avertissement and "LABGUARD_RECHERCHE" not in os.environ:
                # En attendant Voyage : BM25 seul, le meilleur mode sans vrais vecteurs
                self.mode = "bm25"

    @property
    def voyage_actif(self) -> bool:
        return isinstance(self.vecteurs, VecteursVoyage)

    # ---- correction des mots inconnus (fautes, autres formes du même mot) ----
    def corriger_mot(self, m: str) -> str | None:
        """Forme des documents la plus proche d'un mot de la question, ou None."""
        if m in self.formes or racine(m) in self.vocab:
            return m
        if len(m) < 4 or m.isdigit():
            return None
        tm, meilleur, score_max = _trigrammes(m), None, 0.0
        for f in self.formes:
            if len(f) < 4:
                continue
            k = _prefixe_commun(m, f)
            if k >= max(4, len(m) - 3):  # même début : autre forme du mot (coag → coagulation)
                score = 0.7 + k / 100
            elif m[0] == f[0] and abs(len(m) - len(f)) <= 2:
                # faute de frappe : trigrammes en commun (potasium → potassium). Une faute
                # n'ajoute pas 4 lettres : « alcoolémie » n'est pas une faute pour « alcool ».
                tf = _trigrammes(f)
                score = 2 * len(tm & tf) / (len(tm) + len(tf))
            else:
                continue
            if score > score_max:
                meilleur, score_max = f, score
        return meilleur if score_max >= 0.6 else None

    def reecrire(self, question: str) -> str:
        """Ajoute à la question la forme corrigée de ses mots inconnus des documents."""
        ajouts = []
        for m in dict.fromkeys(mots(question)):
            if (m in STOPWORDS or m in self.formes or m in MOTS_QUESTION
                    or m in MOTS_COURANTS):
                continue
            c = self.corriger_mot(m)
            if c and c != m:
                ajouts.append(c)
        return f"{question} {' '.join(ajouts)}" if ajouts else question

    # ---- recherche ----
    def score(self, q: list[str], i: int, k1=1.4, b=0.75) -> float:
        tf, dl, s = self.tf[i], len(self.docs_termes[i]), 0.0
        for t in set(q):
            if t in tf:
                f = tf[t]
                s += self.idf[t] * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avgdl))
        return s

    def chercher(self, question: str, k: int = 4, mode: str | None = None) -> list[tuple[float, Passage]]:
        """Passages les plus pertinents, avec leur score BM25 (0 si trouvé seulement par les vecteurs).

        mode : « bm25 » (mots exacts), « hybride » (BM25 + vecteurs, fusion RRF),
        « hybride+rerank » (hybride, puis les 10 premiers sont re-triés finement).
        """
        mode = mode or self.mode
        question = self.reecrire(question)
        q = termes(question, avec_synonymes=True)
        bm25 = [self.score(q, i) for i in range(len(self.passages))]
        ordre_bm25 = [i for i in sorted(range(len(bm25)), key=lambda i: -bm25[i]) if bm25[i] > 0]
        if mode == "bm25":
            return [(bm25[i], self.passages[i]) for i in ordre_bm25[:k]]

        self.repli = ""
        try:
            sims = self.vecteurs.similarites(question)
        except Exception as e:
            # Voyage indisponible (panne, limite de débit) : BM25 seul, le meilleur mode
            # sans vrais vecteurs (les vecteurs locaux font moins bien, voir evaluation.py).
            self.repli = f"BM25 seul ({_cause(e)})"
            return [(bm25[i], self.passages[i]) for i in ordre_bm25[:k]]
        ordre_vec = [i for i in sorted(range(len(sims)), key=lambda i: -sims[i])[:20] if sims[i] > 0]
        fusion = _fusion_rrf([ordre_bm25, ordre_vec])
        ordre = sorted(fusion, key=lambda i: -fusion[i])
        if mode == "hybride+rerank":
            ordre = self.reranker(question, ordre[:10], fusion) + ordre[10:]
        return [(bm25[i], self.passages[i]) for i in ordre[:k]]

    def reranker(self, question: str, candidats: list[int], fusion: dict[int, float]) -> list[int]:
        """Re-trie les candidats en lisant chaque passage en entier.

        Si Voyage est activé : modèle de reranking Voyage (lit question + passage ensemble).
        Sinon : score local = part des mots importants de la question présents dans le
        passage + pertinence de sa meilleure phrase + (un peu) le classement hybride.
        """
        if voyage_disponible() and candidats:
            try:
                data = _voyage("rerank", {
                    "query": question, "model": os.environ.get("LABGUARD_VOYAGE_RERANK", "rerank-3"),
                    "documents": [self.passages[i].source + "\n" + self.passages[i].texte for i in candidats]})
                return [candidats[d["index"]] for d in sorted(data, key=lambda d: -d["relevance_score"])]
            except Exception as e:  # repli sur le reranking local
                self.repli = ", ".join(x for x in (self.repli, f"reranking local ({_cause(e)})") if x)
        q = set(termes(question, avec_synonymes=True))
        poids_q = sum(self.idf.get(x, 0) for x in q if x in self.vocab) or 1.0
        duree = bool(DUREE_Q.search(sans_accents(question.lower())))
        f_max = max((fusion[i] for i in candidats), default=1.0)

        def note(i: int) -> float:
            p = self.passages[i]
            phrases = [score_phrase(ph, p, q, self.idf) * (1.3 if duree and DUREE_P.search(ph) else 1)
                       for ph in p.phrases] or [0.0]
            return (couverture(self, question, p) + min(max(phrases) / poids_q, 1.0)
                    + 0.5 * fusion[i] / f_max)

        return sorted(candidats, key=lambda i: -note(i))

    def document(self, code: str) -> list[Passage]:
        return [p for p in self.passages if p.doc == code]

    def termes_inconnus(self, question: str) -> list[str]:
        """Mots de contenu de la question absents de tous les documents (même corrigés)."""
        inconnus = []
        # Nom composé d'une lettre ou d'un code court : « vitamine D », « facteur VIII »,
        # « hépatite E ». « vitamine » existe dans les documents, mais pas « vitamine D ».
        norm = " ".join(mots(question))
        for m in COMPOSES.finditer(norm):
            if not any(re.search(rf"\b{re.escape(m.group(0))}\b", t) for t in self.textes_norm):
                inconnus.append(m.group(0))
        for m in mots(question):
            if (m in STOPWORDS or m in MOTS_QUESTION or m in MOTS_COURANTS or m.isdigit()
                    or len(m) < 3):
                continue
            if any(racine(s) in self.vocab for s in SYNONYMES.get(m, [])):
                continue
            if self.corriger_mot(m) is None:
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
# Question qui demande explicitement une durée (« combien de temps », « jusqu'à quand »…)
DEMANDE_DUREE = re.compile(r"combien de temps|jusqu.?a quand|stabilit|conserv", re.I)
DUREE_P = re.compile(r"\d+\s*(heures?|jours?|minutes?|h\b)", re.I)


# Part minimale des mots importants de la question à retrouver dans une section
# (réglé sur les 4 jeux d'évaluation : 0,5 ne crée aucune invention, 0,6 rate de bonnes réponses).
SEUIL_COUVERTURE = 0.5


def couverture(index: Index, question: str, p: Passage) -> float:
    """Part (pondérée) des mots de contenu de la question présents dans le passage."""
    t_passage = set(termes(f"{p.titre} {p.section} {p.texte}"))
    total = couvert = 0.0
    for m in set(mots(question)):
        if (m in STOPWORDS or m in MOTS_QUESTION or m in MOTS_COURANTS or m.isdigit()
                or len(m) < 2):
            continue
        m = index.corriger_mot(m) or m  # faute de frappe ou autre forme du mot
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


def repondre_hors_ligne(index: Index, question: str, mode: str | None = None) -> dict:
    inconnus = index.termes_inconnus(question)
    resultats = index.chercher(question, mode=mode)
    if inconnus or not resultats:
        detail = f" Termes introuvables : {', '.join(inconnus)}." if inconnus else ""
        return _absent("hors ligne", detail)

    # Couverture : les mots importants de la question doivent se retrouver dans la section
    # (sinon on répondrait à côté). Avec beaucoup de documents, la meilleure phrase ne vient
    # pas toujours de la bonne section : on écarte d'abord les sections qui ne couvrent pas.
    resultats = [(s, p) for s, p in resultats if couverture(index, question, p) >= SEUIL_COUVERTURE]
    if not resultats:
        return _absent("hors ligne")
    q = set(termes(index.reecrire(question), avec_synonymes=True))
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
    # Seuil : la meilleure phrase doit couvrir une part suffisante de la question
    poids_question = sum(index.idf.get(x, 0) for x in q if x in index.vocab) or 1
    if meilleur / poids_question < 0.25:
        return _absent("hors ligne")

    retenus = [c for c in candidats if c[0] >= 0.6 * meilleur][:3]
    # Question sur un délai, mais aucun extrait retenu ne donne de durée : ne pas répondre à côté
    if DEMANDE_DUREE.search(sans_accents(question.lower())) and not any(DUREE_P.search(ph) and couverture(index, question, p) >= SEUIL_COUVERTURE
                         for _, ph, p in retenus):
        return _absent("hors ligne")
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


def repondre(index: Index, question: str, mode: str | None = None) -> dict:
    """mode : force la recherche (bm25, hybride, hybride+rerank) en mode hors ligne."""
    if mode:
        return repondre_hors_ligne(index, question, mode=mode)
    if claude_disponible():
        try:
            return repondre_claude(index, question)
        except Exception as e:  # repli sur le mode hors ligne si l'API échoue
            r = repondre_hors_ligne(index, question)
            r["avertissement"] = f"Claude indisponible ({type(e).__name__}), réponse en mode hors ligne."
            return r
    return repondre_hors_ligne(index, question)
