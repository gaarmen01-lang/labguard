"""Teste Labguard en mode hors ligne : questions avec et sans réponse dans les documents."""
from pathlib import Path
from rag import Index, repondre_hors_ligne

QUESTIONS = [
    # (question, l'info existe-t-elle dans les documents ?)
    ("Est-ce qu'une analyse biomoléculaire sur un tube hépariné est conforme ?", True),
    ("Une PCR sur tube EDTA, c'est conforme ?", True),
    ("Peut-on encore ajouter une ferritine sur une prise de sang reçue il y a 4 jours ?", True),
    ("Peut-on ajouter un potassium sur un prélèvement de 4 jours ?", True),
    ("Quel est le délai pour un TCA sur tube citrate ?", True),
    ("Quel tube pour une vitesse de sédimentation ?", True),
    ("Combien de temps pour acheminer un ECBU ?", True),
    ("Peut-on envoyer un gaz du sang par pneumatique ?", True),
    ("Que faire d'un tube sans identification ?", True),
    ("Peut-on ajouter une procalcitonine sur un prélèvement de 4 jours ?", False),
    ("Quelle est la stabilité de la troponine après centrifugation ?", False),
    ("Quel est le prix d'une analyse de vitamine D ?", False),
]

# Limites connues du mode hors ligne (recherche par mots-clés, sans raisonnement).
# Le mode Claude est fait pour ces cas. Affichées, mais pas comptées comme échec.
LIMITES = [
    # Demande de déduire que « moitié » < « au moins 90 % » : il faut raisonner.
    ("Un tube citrate rempli à moitié est-il accepté pour l'hémostase ?", True),
    # « lithium » existe dans les documents (héparine de lithium) mais pas le dosage du lithium.
    ("Quel tube pour un dosage de lithium ?", False),
]

def main():
    index = Index(Path(__file__).parent / "docs")
    print(f"{len(index.passages)} passages indexés\n")
    ok = 0
    for q, attendu in QUESTIONS:
        r = repondre_hors_ligne(index, q)
        bon = r["trouve"] == attendu
        ok += bon
        print(("OK  " if bon else "ÉCHEC"), "|", q)
        if r["trouve"]:
            for e in r["extraits"]:
                print("      -", e["texte"], "\n        ↳", e["source"])
        else:
            print("      ->", r["reponse"])
    print(f"\n{ok}/{len(QUESTIONS)} comportements attendus")
    print("\nLimites connues du mode hors ligne :")
    for q, attendu in LIMITES:
        r = repondre_hors_ligne(index, q)
        print("  ", "OK  " if r["trouve"] == attendu else "LIMITE", "|", q, "->",
              "extraits affichés" if r["trouve"] else "pas trouvé")
    return ok == len(QUESTIONS)

if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
