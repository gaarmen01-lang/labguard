"""Génère 10 PDF FICTIFS de procédures pré-analytiques pour tester Labguard.

Toutes les valeurs sont inventées pour l'exemple. Elles ne doivent JAMAIS
servir dans un vrai laboratoire.

Usage : python generate_docs.py   (écrit dans ./docs)
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

AVERTISSEMENT = ("DOCUMENT FICTIF – Laboratoire d'exemple « Labguard ». "
                 "Valeurs inventées, ne pas utiliser en pratique.")

DOCS = [
    {
        "code": "LG-PRE-001",
        "titre": "Guide des tubes de prélèvement sanguin",
        "sections": [
            ("1. Objet", [
                "Ce document décrit les tubes utilisés au laboratoire, leur additif et les analyses pour lesquelles ils sont conformes.",
            ]),
            ("2. Catalogue des tubes", [
                "Tube bouchon rouge ou jaune (sérum, avec ou sans gel séparateur) : biochimie générale, immunologie, sérologies, dosages hormonaux.",
                "Tube bouchon vert (héparine de lithium, avec gel) : biochimie en urgence, ionogramme, troponine. Ne convient pas à la biologie moléculaire.",
                "Tube bouchon violet (EDTA K2) : hématologie (NFS), HbA1c, groupe sanguin, biologie moléculaire (PCR, charge virale).",
                "Tube bouchon blanc ou nacré (EDTA avec gel, PPT) : charges virales VIH, VHB et VHC.",
                "Tube bouchon bleu clair (citrate de sodium 3,2 %) : hémostase (TP, TCA, fibrinogène, D-dimères).",
                "Tube bouchon gris (fluorure de sodium / oxalate) : glucose, lactate.",
                "Tube bouchon noir (citrate 3,8 %, rapport 1/4) : vitesse de sédimentation (VS).",
            ]),
            ("3. Ordre de remplissage des tubes", [
                "L'ordre obligatoire est : flacons d'hémoculture, citrate (bleu), sérum (rouge/jaune), héparine (vert), EDTA (violet), fluorure (gris).",
                "Le non-respect de l'ordre peut contaminer les tubes par les additifs (ex. EDTA dans le tube sérum : fausse hyperkaliémie et hypocalcémie).",
            ]),
            ("4. Homogénéisation", [
                "Chaque tube doit être retourné doucement 5 à 10 fois immédiatement après le prélèvement. Ne jamais secouer.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-002",
        "titre": "Biologie moléculaire : exigences pré-analytiques",
        "sections": [
            ("1. Domaine d'application", [
                "Ce document s'applique aux analyses de biologie moléculaire (biomoléculaire) : PCR qualitatives, charges virales (VIH, VHB, VHC, CMV), génotypage (Facteur V Leiden, mutation du gène de la prothrombine, HFE).",
            ]),
            ("2. Tubes conformes", [
                "Tube EDTA (bouchon violet) : conforme pour toutes les analyses de biologie moléculaire sur sang total ou plasma.",
                "Tube EDTA avec gel (PPT, bouchon blanc) : conforme pour les charges virales VIH, VHB, VHC.",
                "Tube citrate (bouchon bleu) : accepté uniquement pour le génotypage Facteur V Leiden et prothrombine si un tube EDTA n'est pas disponible.",
            ]),
            ("3. Tubes non conformes", [
                "Tube hépariné (bouchon vert) : NON CONFORME pour toute analyse de biologie moléculaire. L'héparine inhibe l'enzyme de PCR (Taq polymérase) et provoque des faux négatifs. L'échantillon est refusé et un nouveau prélèvement sur EDTA est demandé.",
                "Tube sec ou tube sérum (bouchon rouge ou jaune) : non conforme pour les charges virales (plasma obligatoire). Accepté pour les PCR sérologiques désignées dans le catalogue des analyses.",
                "Tube fluorure (bouchon gris) : non conforme.",
            ]),
            ("4. Délais et conservation", [
                "Charges virales : centrifugation dans les 6 heures après le prélèvement. Plasma conservé 3 jours à 2-8 °C ou congelé à -20 °C au-delà.",
                "Génotypage sur sang total EDTA : stable 7 jours à 2-8 °C. Ne pas congeler le sang total.",
                "Un échantillon reçu hors délai pour une charge virale est non conforme et doit être signalé au biologiste.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-003",
        "titre": "Stabilité des échantillons et ajout d'analyses",
        "sections": [
            ("1. Principe", [
                "Un ajout d'analyse est une demande faite après la réception de l'échantillon. Il est accepté uniquement si le délai de stabilité du paramètre n'est pas dépassé, en tenant compte de l'heure du prélèvement (et non de l'heure de réception).",
                "Les échantillons sont conservés en sérothèque à 2-8 °C pendant 7 jours après le prélèvement, puis éliminés.",
                "La demande d'ajout doit être faite par le prescripteur, par écrit ou par téléphone tracé dans le système informatique.",
            ]),
            ("2. Délais maximum d'ajout (sérum décanté conservé à 2-8 °C)", [
                "Potassium : 6 heures. Au-delà, ajout refusé (libération du potassium des globules rouges).",
                "Glucose (tube fluorure) : 48 heures.",
                "Créatinine, urée : 5 jours.",
                "CRP : 7 jours.",
                "Ferritine : 7 jours.",
                "TSH, T4 libre : 5 jours.",
                "Vitamine B12, folates : 48 heures (protéger de la lumière).",
                "Bilan lipidique (cholestérol, triglycérides) : 5 jours.",
                "Transaminases (ALAT, ASAT) : 3 jours.",
                "LDH : 24 heures.",
                "Sérologies (hépatites, VIH) : 7 jours.",
            ]),
            ("3. Délais maximum d'ajout sur sang total EDTA (2-8 °C)", [
                "NFS : 24 heures. HbA1c : 7 jours. Réticulocytes : 48 heures.",
            ]),
            ("4. Ajout hors délai", [
                "Si le délai est dépassé, l'ajout est refusé : le technologue informe le prescripteur et demande un nouveau prélèvement. Aucun résultat ne peut être rendu « sous réserve » sans validation du biologiste.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-004",
        "titre": "Hémostase : conformité des échantillons",
        "sections": [
            ("1. Tube", [
                "Tube citrate de sodium 3,2 % (bouchon bleu clair) exclusivement.",
            ]),
            ("2. Remplissage", [
                "Le tube doit être rempli jusqu'au trait (tolérance : au moins 90 % du volume nominal). Un tube sous-rempli fausse le rapport sang/anticoagulant et allonge le TP et le TCA : il est non conforme.",
                "En cas de prélèvement avec unité à ailette (épicrânienne), un tube de purge doit être prélevé en premier.",
            ]),
            ("3. Délais", [
                "TP / INR : analyse dans les 24 heures, tube non centrifugé, à température ambiante.",
                "TCA, facteurs de coagulation : analyse dans les 4 heures.",
                "TCA chez un patient sous héparine non fractionnée : centrifugation dans l'heure.",
                "D-dimères, fibrinogène : 8 heures.",
                "Ne jamais réfrigérer un tube d'hémostase avant centrifugation (activation du facteur VII).",
            ]),
            ("4. Critères de refus spécifiques", [
                "Tube coagulé, tube sous-rempli, hématocrite supérieur à 55 % sans tube adapté, hémolyse visible.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-005",
        "titre": "Hématologie : conformité des échantillons",
        "sections": [
            ("1. NFS", [
                "Tube EDTA K2 (bouchon violet), rempli au minimum à la moitié. Analyse dans les 24 heures à température ambiante ou 48 heures à 2-8 °C.",
                "Présence d'un caillot : échantillon non conforme, refus de la NFS.",
            ]),
            ("2. Frottis sanguin", [
                "Le frottis doit être réalisé dans les 4 heures après le prélèvement pour éviter les artefacts morphologiques.",
            ]),
            ("3. Vitesse de sédimentation (VS)", [
                "Tube citrate 3,8 % (bouchon noir). Analyse dans les 4 heures à température ambiante.",
            ]),
            ("4. Thrombopénie sur EDTA", [
                "En cas de suspicion d'agrégation plaquettaire liée à l'EDTA (pseudo-thrombopénie), un contrôle sur tube citrate est demandé.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-006",
        "titre": "Critères de non-conformité et refus des échantillons",
        "sections": [
            ("1. Identification", [
                "Tout échantillon doit porter au minimum le nom, le prénom et la date de naissance du patient. Un tube sans identification est refusé et ne peut pas être ré-étiqueté.",
                "Une discordance entre le tube et la demande est une non-conformité majeure : l'échantillon est bloqué et le biologiste est prévenu.",
            ]),
            ("2. Échantillon", [
                "Hémolyse : index d'hémolyse supérieur à 100 : potassium, LDH et ASAT non rendus. Les autres paramètres sont rendus avec commentaire.",
                "Lipémie importante : ultracentrifugation avant analyse si possible, sinon commentaire.",
                "Volume insuffisant : le technologue priorise les analyses selon les règles du biologiste.",
                "Mauvais tube pour l'analyse demandée : refus et demande d'un nouveau prélèvement.",
            ]),
            ("3. Échantillons irremplaçables", [
                "Les échantillons irremplaçables (LCR, biopsie, prélèvement néonatal) ne sont jamais éliminés : ils sont analysés après accord du biologiste, avec commentaire sur la non-conformité.",
            ]),
            ("4. Enregistrement", [
                "Toute non-conformité est enregistrée dans le système informatique avec le code adapté.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-007",
        "titre": "Urines : prélèvement et conservation",
        "sections": [
            ("1. ECBU (examen cytobactériologique des urines)", [
                "Urines du milieu de jet après toilette. Acheminement dans les 2 heures à température ambiante, ou 24 heures à 2-8 °C, ou 48 heures dans un tube avec acide borique.",
            ]),
            ("2. Urines de 24 heures", [
                "Recueil dans le flacon fourni par le laboratoire. Pour les catécholamines, le flacon contient un conservateur acide.",
                "Le volume total doit être noté sur la demande.",
            ]),
            ("3. Chimie urinaire sur échantillon", [
                "Protéines, créatinine, microalbumine : 7 jours à 2-8 °C.",
            ]),
            ("4. Non-conformités", [
                "Pot non stérile pour un ECBU, délai dépassé sans conservateur : refus.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-008",
        "titre": "Microbiologie : prélèvements et délais",
        "sections": [
            ("1. Hémocultures", [
                "Deux flacons (aérobie et anaérobie) par prélèvement, 8 à 10 ml de sang par flacon. Ne pas réfrigérer. Incubation au laboratoire dans les 4 heures.",
            ]),
            ("2. Écouvillons", [
                "Écouvillon avec milieu de transport : 48 heures à température ambiante. Écouvillon sec : 2 heures.",
            ]),
            ("3. Prélèvements respiratoires pour PCR", [
                "Écouvillon nasopharyngé dans milieu de transport viral : 72 heures à 2-8 °C.",
            ]),
            ("4. Selles", [
                "Coproculture : 2 heures à température ambiante, ou 24 heures en milieu de transport.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-009",
        "titre": "Transport et conservation des échantillons",
        "sections": [
            ("1. Températures de transport", [
                "Par défaut, les échantillons sanguins sont transportés à température ambiante (15-25 °C).",
                "Transport sur glace obligatoire : ammoniémie, lactate (si tube non fluoré), gaz du sang différés, ACTH.",
            ]),
            ("2. Pneumatique", [
                "Le transport par pneumatique est interdit pour les gaz du sang, les LCR et les poches de sang.",
            ]),
            ("3. Délai de centrifugation", [
                "Les tubes sérum et héparine doivent être centrifugés dans les 2 heures après le prélèvement. Au-delà, le potassium et le glucose (tube non fluoré) ne sont pas rendus.",
            ]),
            ("4. Sous-traitance", [
                "Les échantillons envoyés à un laboratoire extérieur sont décantés, identifiés et congelés à -20 °C si le délai d'envoi dépasse 24 heures.",
            ]),
        ],
    },
    {
        "code": "LG-PRE-010",
        "titre": "Analyses particulières : conditions spécifiques",
        "sections": [
            ("1. Ammoniémie", [
                "Tube EDTA ou héparine, sur glace, analyse dans les 30 minutes. Patient à jeun, sans garrot prolongé.",
            ]),
            ("2. Gaz du sang", [
                "Seringue héparinée, sans bulle d'air. Analyse dans les 15 minutes à température ambiante, ou 60 minutes sur glace.",
            ]),
            ("3. ACTH et hormones labiles", [
                "ACTH : tube EDTA pré-refroidi, transport sur glace, centrifugation à 4 °C dans l'heure.",
                "Cortisol : prélèvement à 8 heures sauf demande contraire.",
            ]),
            ("4. Bilan martial", [
                "Fer sérique : prélèvement le matin, à jeun. Ferritine : pas de condition de jeûne.",
            ]),
            ("5. Médicaments (suivi thérapeutique)", [
                "Prélèvement en résiduel, juste avant la prise suivante. Noter l'heure de la dernière prise sur la demande.",
                "Tube avec gel séparateur non conforme pour certains médicaments (adsorption sur le gel) : utiliser un tube sec sans gel.",
            ]),
        ],
    },
]


def build(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    warn = ParagraphStyle("warn", parent=styles["Normal"], textColor=colors.red, fontSize=9)
    body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.5, leading=14, spaceAfter=4)
    paths = []
    for d in DOCS:
        path = out_dir / f"{d['code']}.pdf"
        doc = SimpleDocTemplate(str(path), pagesize=A4, title=f"{d['code']} {d['titre']}",
                                leftMargin=2 * cm, rightMargin=2 * cm)
        story = [Paragraph(AVERTISSEMENT, warn), Spacer(1, 8),
                 Paragraph(f"{d['code']} – {d['titre']}", styles["Title"]),
                 Paragraph("Version 1 – Laboratoire d'exemple Labguard", styles["Italic"]), Spacer(1, 10)]
        for heading, paras in d["sections"]:
            story.append(Paragraph(heading, styles["Heading2"]))
            for p in paras:
                story.append(Paragraph(p, body))
        doc.build(story)
        paths.append(path)
    return paths


if __name__ == "__main__":
    for p in build(Path(__file__).parent / "docs"):
        print("écrit", p)
