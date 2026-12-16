"""Génère le corpus de test de Labguard : 100 PDF FICTIFS dans corpus/pdf/.

- les 10 documents d'origine (LG-PRE-001 à 010, repris de generate_docs.py) ;
- 55 fiches analyses (LG-ANA-001 à 055), toutes sur le même modèle ;
- 26 procédures pré-analytiques (LG-PRE-011 à 036), avec tableaux, glossaire et FAQ ;
- 7 documents qualité et organisation (LG-QUA, LG-ADM) : hors sujet, pour vérifier
  qu'ils ne polluent pas les réponses ;
- 2 anciennes versions ARCHIVÉES (LG-ARC) aux valeurs périmées : piège volontaire.

Toutes les valeurs sont inventées. Ne jamais les utiliser dans un vrai laboratoire.

Usage : python corpus/generer_corpus.py   (nécessite reportlab : requirements-dev.txt)
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI.parent))

from fiches_analyses import ANALYSES  # noqa: E402
from generate_docs import AVERTISSEMENT, DOCS as DOCS_ORIGINE  # noqa: E402
from procedures import ARCHIVE, ARCHIVES, PROCEDURES  # noqa: E402

SORTIE = ICI / "pdf"


def fiche(num: int, a: tuple) -> dict:
    (nom, autres, secteur, tube, volume, patient, transport,
     amb, frigo, congel, ajout, refus, rendu) = a
    return {
        "code": f"LG-ANA-{num:03d}",
        "titre": f"Fiche analyse : {nom}",
        "sections": [
            ("1. Identification de l'analyse", [f"Analyse : {nom}. Autres noms : {autres}. Secteur : {secteur}."]),
            ("2. Tube et volume", [f"Tube : {tube.rstrip('.')}.", f"Volume minimum : {volume}."]),
            ("3. Préparation du patient", [patient]),
            ("4. Transport et centrifugation", [transport]),
            ("5. Stabilité de l'échantillon", [
                f"Température ambiante (15-25 °C) : {amb}",
                f"Réfrigéré (2-8 °C) : {frigo}",
                f"Congelé : {congel}",
            ]),
            ("6. Ajout d'analyse", [f"Délai maximum d'ajout pour {nom} : {ajout}"]),
            ("7. Critères de refus propres à l'analyse", [
                refus, "Les critères généraux de refus sont décrits dans LG-PRE-006."]),
            ("8. Délai de rendu", [rendu]),
        ],
    }


def tous_les_documents() -> list[dict]:
    docs = list(DOCS_ORIGINE)
    docs += [fiche(i, a) for i, a in enumerate(ANALYSES, start=1)]
    docs += PROCEDURES + ARCHIVES
    return docs


def construire(d: dict, dossier: Path) -> Path:
    styles = getSampleStyleSheet()
    rouge = ParagraphStyle("rouge", parent=styles["Normal"], textColor=colors.red, fontSize=9)
    corps = ParagraphStyle("corps", parent=styles["Normal"], fontSize=10.5, leading=14, spaceAfter=4)
    cellule = ParagraphStyle("cellule", parent=styles["Normal"], fontSize=9.5, leading=12)
    chemin = dossier / f"{d['code']}.pdf"
    pdf = SimpleDocTemplate(str(chemin), pagesize=A4, title=f"{d['code']} {d['titre']}",
                            leftMargin=2 * cm, rightMargin=2 * cm)
    histoire = [Paragraph(AVERTISSEMENT, rouge)]
    if d.get("archive"):
        histoire.append(Paragraph(f"<b>{ARCHIVE}</b>", rouge))
    version = "Version 0 (archivée)" if d.get("archive") else "Version 1"
    histoire += [Spacer(1, 8), Paragraph(f"{d['code']} – {d['titre']}", styles["Title"]),
                 Paragraph(f"{version} – Laboratoire d'exemple Labguard", styles["Italic"]),
                 Spacer(1, 10)]
    for titre, elements in d["sections"]:
        histoire.append(Paragraph(titre, styles["Heading2"]))
        for e in elements:
            if isinstance(e, tuple) and e[0] == "tableau":
                lignes = [[Paragraph(str(c), cellule) for c in ligne] for ligne in e[1]]
                t = Table(lignes, repeatRows=1, hAlign="LEFT")
                t.setStyle(TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]))
                histoire += [t, Spacer(1, 6)]
            else:
                histoire.append(Paragraph(e, corps))
    pdf.build(histoire)
    return chemin


def main() -> int:
    SORTIE.mkdir(parents=True, exist_ok=True)
    docs = tous_les_documents()
    codes = [d["code"] for d in docs]
    assert len(codes) == len(set(codes)), "codes en double"
    for d in docs:
        construire(d, SORTIE)
    print(f"{len(docs)} PDF écrits dans {SORTIE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
