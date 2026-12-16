"""Procédures, documents qualité et archives FICTIFS du corpus de test de Labguard.

Toutes les valeurs sont INVENTÉES. Ne jamais les utiliser dans un vrai laboratoire.

Format d'une section : (titre, [éléments]) ; un élément est un paragraphe (texte)
ou un tableau : ("tableau", [ligne d'en-tête, ligne, ...]).
Un titre qui ne commence pas par « 1. », « 2. »… n'est pas reconnu comme section :
le document est alors découpé par page (c'est voulu pour le glossaire et la FAQ).

Sujets volontairement ABSENTS (le chatbot doit répondre qu'il ne trouve pas) :
procalcitonine, troponine, PSA, vitamine D, prix des analyses, horaires d'ouverture,
LCR, alcoolémie, spermogramme, électrophorèse, amylase, ciclosporine, contact en cas
de panne d'automate.
"""

T = "tableau"

PROCEDURES = [
    {"code": "LG-PRE-011", "titre": "Centrifugation des échantillons", "sections": [
        ("1. Objet", ["Ce document fixe les paramètres de centrifugation selon le type de tube et les délais à respecter avant centrifugation."]),
        ("2. Paramètres par type de tube", [
            (T, [["Tube", "Vitesse", "Durée", "Température"],
                 ["Sérum avec ou sans gel (rouge, jaune)", "2000 g", "10 minutes", "Ambiante"],
                 ["Héparine de lithium (vert)", "2000 g", "10 minutes", "Ambiante"],
                 ["Citrate hémostase (bleu)", "2500 g", "15 minutes", "Ambiante"],
                 ["EDTA pour plasma (violet, blanc)", "2000 g", "10 minutes", "Ambiante ou 4 °C selon l'analyse"],
                 ["Tube pour ACTH ou ammoniémie", "2000 g", "10 minutes", "4 °C"]]),
            "Le plasma pauvre en plaquettes (hémostase) doit contenir moins de 10 000 plaquettes par µL : la double centrifugation est obligatoire avant congélation.",
        ]),
        ("3. Coagulation avant centrifugation", [
            "Un tube sérum doit reposer 30 minutes en position verticale avant centrifugation pour que le caillot se forme. Un tube sérum centrifugé trop tôt donne des filaments de fibrine qui bouchent les aiguilles des automates.",
            "Un tube sérum avec activateur de coagulation peut être centrifugé après 15 minutes.",
        ]),
        ("4. Recentrifugation", [
            "Un tube avec gel séparateur ne doit jamais être recentrifugé : le gel ne se reforme pas correctement et le potassium remonte.",
        ]),
        ("5. Équilibrage", [
            "La centrifugeuse doit être équilibrée avec des tubes de même volume placés face à face. Un tube d'eau sert de contrepoids si besoin.",
        ]),
    ]},
    {"code": "LG-PRE-012", "titre": "Hémocultures : prélèvement et acheminement", "sections": [
        ("1. Indication", ["Les hémocultures sont prélevées en cas de fièvre supérieure à 38,5 °C, d'hypothermie inférieure à 36 °C, de frissons ou de suspicion de sepsis, de préférence avant toute antibiothérapie."]),
        ("2. Volume et nombre de flacons", [
            "Adulte : 8 à 10 mL de sang par flacon. Un prélèvement comprend un flacon aérobie et un flacon anaérobie.",
            "Un flacon rempli à moins de 3 mL est non conforme : le risque de faux négatif est élevé. Il est tout de même mis en culture avec un commentaire.",
            "Enfant : flacon pédiatrique unique, 1 à 3 mL selon le poids.",
            "Le prélèvement unique est recommandé : 40 à 60 mL en une seule ponction répartis dans 4 à 6 flacons.",
        ]),
        ("3. Ordre de remplissage", [
            "Avec un dispositif à ailette, remplir d'abord le flacon aérobie (purge de l'air de la tubulure), puis le flacon anaérobie. Les flacons d'hémoculture passent toujours avant les tubes de biochimie.",
        ]),
        ("4. Désinfection", [
            "Désinfection de la peau avec un antiseptique alcoolique, temps de séchage de 30 secondes minimum. Désinfecter aussi l'opercule des flacons. Ne plus palper la veine après désinfection.",
        ]),
        ("5. Acheminement et conservation", [
            "Acheminement au laboratoire à température ambiante, le plus vite possible : les flacons doivent être mis en incubation dans les 4 heures après le prélèvement.",
            "Ne jamais réfrigérer ni mettre sur glace un flacon d'hémoculture.",
        ]),
    ]},
    {"code": "LG-PRE-013", "titre": "Prélèvements pédiatriques et néonatals", "sections": [
        ("1. Matériel", ["Chez l'enfant de moins de 2 ans, utiliser des microtubes (0,5 mL) de même code couleur que les tubes adultes."]),
        ("2. Volumes minimums en microtube", [
            (T, [["Analyse", "Microtube", "Volume minimum"],
                 ["NFS", "EDTA (violet)", "250 µL"],
                 ["Ionogramme, créatinine", "Héparine de lithium (vert)", "300 µL"],
                 ["Bilirubine", "Héparine de lithium (vert), ambré", "200 µL"],
                 ["CRP", "Héparine de lithium (vert)", "200 µL"],
                 ["Hémostase", "Citrate pédiatrique 1 mL", "Remplissage jusqu'au trait"]]),
        ]),
        ("3. Prélèvement capillaire au talon", [
            "Le prélèvement capillaire se fait sur la face latérale du talon, jamais au centre. Réchauffer le talon 3 minutes avant la ponction. Essuyer la première goutte.",
            "Le prélèvement capillaire est interdit pour l'hémostase et les gaz du sang artériels.",
        ]),
        ("4. Dépistage néonatal sur buvard", [
            "Le buvard du dépistage néonatal est prélevé à 72 heures de vie (entre 48 et 72 heures accepté). Chaque cercle doit être rempli en une seule goutte, des deux côtés.",
            "Le buvard sèche 2 heures à plat, à l'abri de la lumière, et est envoyé dans les 24 heures. Ne jamais le mettre dans un sachet plastique fermé.",
        ]),
        ("5. Volume total", [
            "Le volume total prélevé chez un nouveau-né ne doit pas dépasser 1 % de la masse sanguine sur 24 heures. En cas de volume insuffisant, le biologiste fixe l'ordre de priorité des analyses.",
        ]),
    ]},
    {"code": "LG-PRE-014", "titre": "Prélèvement sur cathéter et sur voie veineuse", "sections": [
        ("1. Principe", ["Le prélèvement sur cathéter est toléré si la ponction veineuse est impossible. Il expose à la dilution par la perfusion et à la contamination par l'héparine."]),
        ("2. Purge", [
            "Arrêter la perfusion 2 minutes avant le prélèvement. Purger le cathéter : prélever et jeter 5 mL de sang (adulte) ou 2 fois le volume mort du cathéter (enfant).",
        ]),
        ("3. Analyses interdites sur cathéter", [
            "Hémostase sur un cathéter rincé à l'héparine : interdit (TCA faussement allongé).",
            "Dosage d'un médicament sur la voie où il est perfusé : interdit.",
            "Hémocultures sur cathéter : seulement si le prescripteur suspecte une infection du cathéter, en couple avec une hémoculture périphérique.",
        ]),
        ("4. Traçabilité", ["Le préleveur indique sur la demande « prélèvement sur cathéter » ou « prélèvement sur voie veineuse ». Le laboratoire ajoute un commentaire sur le résultat."]),
    ]},
    {"code": "LG-PRE-015", "titre": "Identitovigilance et étiquetage des échantillons", "sections": [
        ("1. Identification du patient", [
            "Avant tout prélèvement, le préleveur demande au patient de décliner son identité (question ouverte : « Pouvez-vous me donner votre nom et votre date de naissance ? »). Il vérifie le bracelet d'identification pour un patient hospitalisé.",
        ]),
        ("2. Traits d'identité obligatoires", [
            "Nom de naissance, premier prénom de naissance, date de naissance et sexe. Le nom d'usage est ajouté s'il est différent.",
        ]),
        ("3. Étiquetage", [
            "L'étiquette est collée au lit du patient, immédiatement après le prélèvement, jamais à l'avance. L'étiquette est posée verticalement, en laissant une fenêtre pour voir le niveau de remplissage.",
            "Une étiquette collée par-dessus une autre étiquette est non conforme.",
        ]),
        ("4. Informations à reporter sur la demande", [
            "Date et heure exactes du prélèvement, nom du préleveur, service ou adresse de rendu.",
        ]),
        ("5. Erreurs d'identité", [
            "Un tube dont l'identité est discordante avec la demande est bloqué. Il ne peut pas être ré-étiqueté par le laboratoire, sauf échantillon irremplaçable avec accord écrit du biologiste et du prescripteur.",
        ]),
    ]},
    {"code": "LG-PRE-016", "titre": "Bon de demande d'analyses", "sections": [
        ("1. Mentions obligatoires", [
            "Identité complète du patient, identité et signature du prescripteur, analyses demandées, date et heure du prélèvement, identité du préleveur.",
        ]),
        ("2. Renseignements cliniques", [
            "Les renseignements cliniques utiles sont demandés pour certaines analyses : traitement anticoagulant (TP, TCA, anti-Xa), heure de la dernière prise (médicaments), grossesse (β-hCG, RAI), contexte d'urgence.",
        ]),
        ("3. Demande incomplète", [
            "Une demande sans identité du prescripteur est mise en attente : le laboratoire contacte le service. L'échantillon est conservé selon sa stabilité pendant la recherche.",
            "Une demande sans heure de prélèvement : l'heure de réception est utilisée, avec un commentaire. Les analyses dont la stabilité est courte (potassium, hémostase) sont rendues avec réserve.",
        ]),
        ("4. Prescription orale", [
            "Une prescription orale (urgence) est acceptée si elle est confirmée par écrit dans les 24 heures.",
        ]),
    ]},
    {"code": "LG-PRE-017", "titre": "Circuit des examens urgents", "sections": [
        ("1. Signalement", [
            "Les échantillons urgents sont placés dans un sachet rouge avec la mention URGENT, et la case « urgent » de la demande est cochée.",
        ]),
        ("2. Analyses réalisables en urgence", [
            "Ionogramme, créatinine, glucose, lactate, CRP, NFS, TP, TCA, fibrinogène, D-dimères, β-hCG, ammoniémie, gaz du sang, groupe sanguin et RAI.",
        ]),
        ("3. Délai de rendu en urgence", [
            "Le délai de rendu cible en urgence est de 1 heure après la réception pour la biochimie, l'hématologie et l'hémostase. Urgence vitale (sachet rouge et appel téléphonique) : 30 minutes.",
        ]),
        ("4. Résultats critiques", [
            "Un résultat critique (par exemple potassium inférieur à 2,8 ou supérieur à 6,2 mmol/L, hémoglobine inférieure à 7 g/dL, plaquettes inférieures à 20 G/L) est téléphoné au prescripteur dans les 15 minutes. L'appel est tracé avec le nom de la personne contactée.",
        ]),
    ]},
    {"code": "LG-PRE-018", "titre": "Microbiologie : écouvillons et selles", "sections": [
        ("1. Écouvillons", [
            "Utiliser un écouvillon avec milieu de transport (type Amies). Acheminement dans les 48 heures à température ambiante.",
            "Un écouvillon sec sans milieu de transport est accepté seulement s'il arrive dans les 2 heures.",
        ]),
        ("2. Coproculture", [
            "Selles fraîches dans un pot stérile. Acheminement dans les 2 heures à température ambiante, ou 24 heures dans un milieu de transport pour selles (type Cary-Blair).",
            "Une coproculture n'est pas réalisée chez un patient hospitalisé depuis plus de 3 jours (règle des 3 jours), sauf accord du biologiste.",
        ]),
        ("3. Parasitologie des selles", [
            "Selles fraîches. Pour la recherche d'amibes mobiles, l'examen doit être fait dans les 30 minutes : prévenir le laboratoire avant le recueil.",
            "Trois examens sur trois jours différents sont recommandés.",
        ]),
        ("4. Recherche de Clostridioides difficile", [
            "Uniquement sur selles liquides ou molles (prenant la forme du pot). Selles moulées : refus.",
            "Conservation 72 heures à 2-8 °C.",
        ]),
    ]},
    {"code": "LG-PRE-019", "titre": "Prélèvements respiratoires pour PCR virales", "sections": [
        ("1. Analyses concernées", ["PCR grippe A et B, VRS, SARS-CoV-2, panels respiratoires multiplex."]),
        ("2. Prélèvement nasopharyngé", [
            "Écouvillon floqué introduit jusqu'au nasopharynx (environ 8 cm chez l'adulte), rotation 5 secondes. Décharger dans le milieu de transport viral (bouchon rouge) et casser la tige.",
        ]),
        ("3. Conservation", [
            "Milieu de transport viral : 24 heures à température ambiante, 72 heures à 2-8 °C. Au-delà, congélation à -80 °C.",
        ]),
        ("4. Non-conformités", [
            "Écouvillon sec sans milieu : refus. Écouvillon avec milieu de type Amies (bactériologie) : refus pour les PCR virales. Tube qui fuit : refus.",
        ]),
    ]},
    {"code": "LG-PRE-020", "titre": "Liquides de ponction (pleural, péritonéal, articulaire)", "sections": [
        ("1. Champ d'application", ["Liquide pleural, liquide d'ascite, liquide articulaire. Ce document ne traite pas des autres liquides biologiques."]),
        ("2. Répartition des tubes", [
            "Cytologie (numération des cellules) : tube EDTA (bouchon violet).",
            "Biochimie (protéines, glucose, LDH) : tube héparine de lithium (bouchon vert) ou tube sec.",
            "Bactériologie : flacon stérile, et ensemencement de flacons d'hémoculture au lit du patient si le volume le permet.",
            "Recherche de cristaux (liquide articulaire) : tube héparine de lithium ou EDTA, jamais d'oxalate.",
        ]),
        ("3. Délais", [
            "Acheminement dans les 2 heures à température ambiante. La numération cellulaire doit être faite dans les 4 heures.",
        ]),
        ("4. Échantillons irremplaçables", [
            "Les liquides de ponction sont considérés comme irremplaçables : ils sont toujours analysés, avec un commentaire en cas de non-conformité, après accord du biologiste.",
        ]),
    ]},
    {"code": "LG-PRE-021", "titre": "Hyperglycémie provoquée par voie orale (HGPO)", "sections": [
        ("1. Préparation du patient", [
            "Patient à jeun depuis 8 à 12 heures. Alimentation normale (au moins 150 g de glucides par jour) les 3 jours précédents. Pas de tabac pendant l'épreuve.",
        ]),
        ("2. Déroulement", [
            "Prélèvement T0 sur tube fluorure (bouchon gris), puis ingestion de 75 g de glucose dans 300 mL d'eau en moins de 5 minutes. Prélèvement à T120 minutes.",
            "Femme enceinte (dépistage du diabète gestationnel) : prélèvements à T0, T60 et T120 minutes.",
        ]),
        ("3. Conditions", [
            "Le patient reste assis au laboratoire pendant toute l'épreuve. L'épreuve est arrêtée en cas de vomissements : le biologiste est prévenu.",
            "L'épreuve n'est pas réalisée si la glycémie à jeun capillaire dépasse 1,26 g/L : le biologiste est prévenu.",
        ]),
    ]},
    {"code": "LG-PRE-022", "titre": "Prélèvements à domicile et centres de prélèvement externes", "sections": [
        ("1. Transport", [
            "Les échantillons sont transportés dans une mallette isotherme entre 15 et 25 °C, avec un enregistreur de température. Les tubes sont debout, dans un portoir.",
        ]),
        ("2. Délai d'acheminement", [
            "Délai maximum entre le prélèvement et l'arrivée au laboratoire : 4 heures. Les tubes sérum et héparine doivent arriver dans les 2 heures ou être centrifugés sur place.",
            "Les tubes d'hémostase (TCA) et les analyses sur glace ne doivent pas être prélevés à domicile sauf accord du biologiste.",
        ]),
        ("3. Écart de température", [
            "Si l'enregistreur montre une température en dehors de 15-25 °C pendant plus de 30 minutes, les analyses sensibles (potassium, glucose non fluoré, hémostase) ne sont pas rendues. Le biologiste décide pour les autres.",
        ]),
    ]},
    {"code": "LG-PRE-023", "titre": "Envoi des échantillons en sous-traitance", "sections": [
        ("1. Analyses sous-traitées", [
            "Les analyses qui ne sont pas réalisées au laboratoire sont envoyées à un laboratoire partenaire fictif (Laboratoire Exemple Spécialisé). Exemples : BNP, cryoglobulines, génétique constitutionnelle, dosages de vitamines A et E.",
        ]),
        ("2. Préparation", [
            "Le sérum ou le plasma est décanté dans un tube secondaire étiqueté avec l'identité complète du patient et la nature de l'échantillon.",
            "Le délai d'envoi est noté. Au-delà de 24 heures avant l'envoi, l'échantillon est congelé à -20 °C (sauf mention contraire du catalogue du laboratoire partenaire).",
        ]),
        ("3. Emballage", [
            "Triple emballage conforme à la norme UN3373 (matière biologique, catégorie B) : récipient primaire étanche, emballage secondaire avec absorbant, emballage extérieur rigide.",
            "Les échantillons congelés voyagent dans de la carboglace ; les échantillons réfrigérés avec des plaques eutectiques.",
        ]),
        ("4. Suivi", ["Chaque envoi est tracé (date, transporteur, numéro de colis). Les résultats sont reçus par voie électronique et validés par le biologiste avant diffusion."]),
    ]},
    {"code": "LG-PRE-024", "titre": "Cryoglobulines : prélèvement à 37 °C", "sections": [
        ("1. Principe", ["Les cryoglobulines précipitent au froid. Le sang doit rester à 37 °C de la ponction jusqu'à la séparation du sérum, sinon le résultat est faussement négatif."]),
        ("2. Prélèvement", [
            "Deux tubes secs sans gel (bouchon rouge) préchauffés à 37 °C. Le patient doit être à jeun (un sérum lipémique gêne la lecture).",
        ]),
        ("3. Transport", [
            "Transport immédiat dans un thermos ou un bain à 37 °C. Coagulation 2 heures à 37 °C, puis centrifugation à 37 °C.",
        ]),
        ("4. Refus", ["Tube arrivé à température ambiante ou réfrigéré : refus, nouveau prélèvement."]),
    ]},
    {"code": "LG-PRE-025", "titre": "Interférences : hémolyse, ictère et lipémie", "sections": [
        ("1. Mesure des index", [
            "Les automates mesurent trois index sur chaque sérum ou plasma : index d'hémolyse (H), index d'ictère (I) et index de lipémie (L).",
        ]),
        ("2. Tableau des seuils d'hémolyse", [
            (T, [["Paramètre", "Seuil d'index H", "Conduite"],
                 ["Potassium", "100", "Non rendu au-delà"],
                 ["LDH", "100", "Non rendu au-delà"],
                 ["ASAT", "100", "Non rendu au-delà"],
                 ["Phosphore", "50", "Non rendu au-delà"],
                 ["Magnésium", "Hémolyse visible", "Non rendu"],
                 ["ALAT", "200", "Non rendu au-delà"],
                 ["Bilirubine", "300", "Commentaire"],
                 ["Autres paramètres", "-", "Rendus avec commentaire"]]),
        ]),
        ("3. Lipémie", [
            "Index de lipémie supérieur à 500 : ultracentrifugation avant analyse. Les triglycérides sont dosés avant l'ultracentrifugation.",
        ]),
        ("4. Ictère", [
            "Index d'ictère supérieur à 400 : créatinine (méthode enzymatique) et cholestérol rendus avec commentaire.",
        ]),
        ("5. Hémolyse in vivo", [
            "Si une hémolyse est retrouvée sur deux prélèvements successifs bien réalisés, une hémolyse in vivo est suspectée : le biologiste est prévenu et les résultats peuvent être rendus avec commentaire.",
        ]),
    ]},
    {"code": "LG-PRE-026", "titre": "Réception et enregistrement des échantillons", "sections": [
        ("1. Contrôles à réception", [
            "À l'arrivée, le technicien de réception vérifie : concordance identité tube/demande, type de tube, remplissage, délai depuis le prélèvement, température de transport, intégrité (tube cassé, fuite).",
        ]),
        ("2. Horodatage", [
            "L'heure de réception est enregistrée automatiquement au scan de la demande. C'est l'heure du prélèvement, et non l'heure de réception, qui sert au calcul des délais de stabilité.",
        ]),
        ("3. Tube cassé ou qui fuit", [
            "Un tube cassé ou qui a fui dans le sachet est refusé. Le sachet est éliminé avec les précautions du risque biologique et le service est prévenu.",
        ]),
        ("4. Échantillons sans demande", [
            "Un échantillon reçu sans demande est conservé 48 heures à 2-8 °C en attente de la prescription, puis éliminé.",
        ]),
    ]},
    {"code": "LG-PRE-027", "titre": "Conservation des échantillons après analyse (sérothèque)", "sections": [
        ("1. Durées de conservation", [
            (T, [["Échantillon", "Température", "Durée"],
                 ["Sérum et plasma (biochimie)", "2-8 °C", "7 jours"],
                 ["Sang total EDTA (hématologie)", "2-8 °C", "7 jours"],
                 ["Tubes d'hémostase", "Ambiante", "24 heures"],
                 ["Urines", "2-8 °C", "48 heures"],
                 ["Sérums de sérologie (sérothèque longue)", "-20 °C", "1 an"],
                 ["Plasmas de charge virale", "-80 °C", "5 ans"]]),
        ]),
        ("2. Organisation", [
            "Les portoirs de la sérothèque sont rangés par date. Chaque matin, le portoir du jour J-8 est éliminé.",
        ]),
        ("3. Recherche d'un tube", [
            "Le système informatique indique l'emplacement (portoir, ligne, colonne) de chaque tube archivé.",
        ]),
    ]},
    {"code": "LG-PRE-028", "titre": "Immunophénotypage et hématologie spécialisée", "sections": [
        ("1. Immunophénotypage lymphocytaire", [
            "Tube EDTA (bouchon violet), 3 mL. Conservation à température ambiante, analyse dans les 24 heures. Ne jamais réfrigérer (perte de viabilité des cellules).",
        ]),
        ("2. Myélogramme", [
            "Les frottis de moelle sont réalisés au lit du patient et séchés à l'air. Un tube EDTA de moelle est joint si un immunophénotypage ou une étude génétique est demandé.",
        ]),
        ("3. Recherche de schizocytes", [
            "Frottis réalisé dans les 2 heures sur tube EDTA.",
        ]),
        ("4. Recherche de paludisme", [
            "Urgence absolue : tube EDTA acheminé immédiatement. Frottis et goutte épaisse réalisés dans l'heure, résultat rendu dans les 2 heures.",
        ]),
    ]},
    {"code": "LG-PRE-029", "titre": "ECBU chez l'enfant : poche collectrice", "sections": [
        ("1. Pose de la poche", [
            "Toilette soigneuse du siège, puis pose de la poche collectrice stérile adhésive.",
        ]),
        ("2. Durée maximale", [
            "La poche ne doit pas rester en place plus de 30 minutes. Au-delà, elle est retirée et une nouvelle toilette est faite avant la pose d'une nouvelle poche.",
        ]),
        ("3. Transfert", [
            "Les urines sont transférées immédiatement dans un pot stérile ou un tube avec acide borique. Ne jamais envoyer la poche elle-même au laboratoire.",
        ]),
        ("4. Délais", [
            "Mêmes délais que l'ECBU de l'adulte : 2 heures à température ambiante, 24 heures à 2-8 °C, 48 heures avec acide borique.",
        ]),
    ]},
    {"code": "LG-PRE-030", "titre": "Accident d'exposition au sang : bilan au laboratoire", "sections": [
        ("1. Bilan du patient source", [
            "Sérologies VIH, hépatite B (Ag HBs) et hépatite C du patient source, avec son accord. Les échantillons sont traités en urgence : résultat dans les 2 heures.",
        ]),
        ("2. Bilan de la personne exposée", [
            "Sérologies VIH, VHB, VHC et ALAT de référence, prélevés avant toute prophylaxie si possible, et au plus tard dans les 8 jours.",
        ]),
        ("3. Identification", [
            "La demande porte la mention AES. Les tubes sont acheminés en sachet rouge.",
        ]),
    ]},
    {"code": "LG-PRE-031", "titre": "Hygiène du préleveur et désinfection", "sections": [
        ("1. Hygiène des mains", [
            "Friction hydro-alcoolique avant et après chaque patient. Port de gants non stériles pour tout prélèvement sanguin.",
        ]),
        ("2. Antisepsie cutanée", [
            "Prélèvement sanguin standard : antiseptique alcoolique, séchage spontané. Hémocultures : chlorhexidine alcoolique 2 %, séchage de 30 secondes minimum.",
        ]),
        ("3. Garrot", [
            "Le garrot est posé 1 minute au maximum. Il est desserré dès que le sang coule dans le premier tube.",
        ]),
        ("4. Élimination des aiguilles", [
            "Les aiguilles sont jetées immédiatement dans un collecteur à objets piquants, sans recapuchonnage.",
        ]),
    ]},
    {"code": "LG-PRE-032", "titre": "Tubes et matériel de prélèvement : stockage et péremption", "sections": [
        ("1. Stockage", [
            "Les tubes sont stockés entre 4 et 25 °C, à l'abri de la lumière directe.",
        ]),
        ("2. Péremption", [
            "Un tube périmé est non conforme : le vide peut être insuffisant (sous-remplissage) et l'additif dégradé. Les analyses ne sont pas réalisées et un nouveau prélèvement est demandé.",
            "Le service de prélèvement vérifie les dates de péremption chaque lundi et retire les lots qui périment dans le mois.",
        ]),
        ("3. Changement de fournisseur", [
            "Tout nouveau modèle de tube est validé par le laboratoire avant sa mise en service.",
        ]),
    ]},
    {"code": "LG-PRE-033", "titre": "Dépistage urinaire des stupéfiants", "sections": [
        ("1. Recueil", [
            "Pot à urines sans conservateur, 30 mL minimum. Le recueil peut être supervisé si le prescripteur le demande.",
        ]),
        ("2. Contrôle de l'échantillon", [
            "La température des urines est vérifiée dans les 4 minutes après le recueil (normale : 32 à 38 °C). La créatinine urinaire est dosée pour détecter une dilution.",
        ]),
        ("3. Conservation", [
            "7 jours à 2-8 °C. Au-delà, congélation à -20 °C pour une éventuelle confirmation.",
        ]),
        ("4. Molécules recherchées", [
            "Cannabis, opiacés, cocaïne, amphétamines, benzodiazépines, méthadone.",
        ]),
    ]},
    {"code": "LG-PRE-034", "titre": "Prélèvements pour la génétique constitutionnelle", "sections": [
        ("1. Consentement", [
            "Le consentement écrit du patient, signé et daté, doit accompagner tout prélèvement de génétique constitutionnelle, ainsi qu'une attestation de consultation du prescripteur. Sans consentement, l'échantillon est conservé mais l'analyse n'est pas réalisée.",
        ]),
        ("2. Tube", [
            "Tube EDTA (bouchon violet), 2 tubes de 4 mL chez l'adulte, 1 tube de 2 mL chez l'enfant.",
        ]),
        ("3. Conservation", [
            "Sang total : 7 jours à 2-8 °C. Ne pas congeler le sang total. L'ADN extrait est conservé à -20 °C.",
        ]),
    ]},
    {"code": "LG-PRE-035", "titre": "Glossaire du pré-analytique", "sections": [
        ("Termes A à D", [
            "Ajout d'analyse : demande d'une analyse supplémentaire sur un échantillon déjà reçu.",
            "Biologiste : médecin ou pharmacien responsable de la validation des résultats.",
            "Décantation : transfert du sérum ou du plasma dans un tube secondaire après centrifugation.",
            "Délai de stabilité : temps pendant lequel le résultat d'une analyse reste fiable, compté depuis l'heure du prélèvement.",
        ]),
        ("Termes E à P", [
            "Échantillon irremplaçable : échantillon impossible à prélever de nouveau (biopsie, liquide de ponction, prélèvement néonatal).",
            "Plasma : partie liquide du sang prélevé sur anticoagulant. Sérum : partie liquide du sang après coagulation.",
            "PPT : tube EDTA avec gel (bouchon blanc ou nacré), utilisé pour les charges virales.",
            "Pré-analytique : toutes les étapes avant l'analyse : prescription, prélèvement, transport, réception, centrifugation.",
        ]),
        ("Termes R à Z", [
            "Résiduel : prélèvement fait juste avant la prise suivante d'un médicament (concentration la plus basse).",
            "Sérothèque : stockage des sérums après analyse, pour les ajouts et les contrôles.",
            "Tube secondaire : tube aliquote dans lequel on décante le sérum ou le plasma.",
        ]),
    ]},
    {"code": "LG-PRE-036", "titre": "Questions fréquentes à la réception", "sections": [
        ("Question : un tube sans heure de prélèvement est-il refusé ?", [
            "Réponse : non. L'heure de réception est utilisée avec un commentaire (voir LG-PRE-016).",
        ]),
        ("Question : peut-on transvaser le sang d'un tube à un autre ?", [
            "Réponse : non, jamais. Transvaser du sang d'un tube EDTA vers un tube sérum ou d'un tube à un autre contamine l'échantillon par l'additif. L'échantillon est refusé.",
        ]),
        ("Question : un tube reçu à l'envers ou couché est-il conforme ?", [
            "Réponse : oui pour la plupart des analyses. Un tube sérum doit cependant coaguler en position verticale avant la centrifugation.",
        ]),
        ("Question : que faire d'un tube sans étiquette mais accompagné de sa demande ?", [
            "Réponse : il est refusé et ne peut pas être ré-étiqueté (voir LG-PRE-006), sauf échantillon irremplaçable.",
        ]),
        ("Question : un patient peut-il apporter lui-même ses tubes ?", [
            "Réponse : oui, si les tubes sont correctement identifiés, accompagnés de la demande et que les délais et la température de transport sont respectés.",
        ]),
    ]},
    # --- Documents qualité et organisation (distracteurs) ---------------------
    {"code": "LG-QUA-001", "titre": "Contrôle qualité interne", "sections": [
        ("1. Fréquence", ["Chaque paramètre est contrôlé au moins une fois par 24 heures, avec deux niveaux de contrôle (normal et pathologique), et après chaque calibration ou maintenance."]),
        ("2. Règles d'acceptation", [
            "Les règles de Westgard sont appliquées : 1-3s (rejet), 2-2s (rejet), R-4s (rejet), 4-1s et 10x (alerte et recherche de dérive).",
        ]),
        ("3. Contrôle hors limites", [
            "Si un contrôle est hors limites, les analyses du paramètre sont bloquées. Les patients analysés depuis le dernier contrôle conforme sont repassés après correction.",
        ]),
    ]},
    {"code": "LG-QUA-002", "titre": "Entretien et vérification des centrifugeuses", "sections": [
        ("1. Entretien hebdomadaire", ["Nettoyage des godets et de la cuve avec un détergent-désinfectant, chaque vendredi. Vérification de l'absence de bris de verre."]),
        ("2. Vérification annuelle", ["La vitesse (tachymètre), la température et la minuterie sont vérifiées une fois par an par un organisme accrédité. L'écart toléré est de 5 %."]),
        ("3. Tube cassé dans la centrifugeuse", ["Attendre 10 minutes avant d'ouvrir le couvercle (aérosols). Retirer les débris avec une pince, désinfecter la cuve et les godets."]),
    ]},
    {"code": "LG-QUA-003", "titre": "Gestion des déchets d'activités de soins", "sections": [
        ("1. Tri", ["Les tubes, aiguilles et matériels souillés de sang sont éliminés dans la filière DASRI (conteneurs jaunes). Les emballages non souillés vont dans les déchets ménagers."]),
        ("2. Stockage", ["Les conteneurs DASRI pleins sont fermés définitivement et stockés dans le local dédié 72 heures au maximum."]),
        ("3. Élimination des échantillons", ["Les échantillons de la sérothèque sont éliminés dans des fûts DASRI après leur durée de conservation."]),
    ]},
    {"code": "LG-QUA-004", "titre": "Habilitation du personnel au prélèvement", "sections": [
        ("1. Formation initiale", ["Tout nouveau préleveur suit une formation théorique de 4 heures et réalise 20 prélèvements supervisés avant son habilitation."]),
        ("2. Maintien des compétences", ["L'habilitation est revue tous les 2 ans. Un préleveur qui n'a pas prélevé depuis plus de 6 mois refait 5 prélèvements supervisés."]),
        ("3. Habilitations particulières", ["Les gaz du sang artériels, les prélèvements néonatals et les tests dynamiques nécessitent une habilitation spécifique."]),
    ]},
    {"code": "LG-QUA-005", "titre": "Surveillance des températures des enceintes", "sections": [
        ("1. Enceintes concernées", ["Réfrigérateurs (2-8 °C), congélateurs (-20 °C et -80 °C), étuves (37 °C) et salles techniques."]),
        ("2. Enregistrement", ["Les températures sont enregistrées en continu par des sondes reliées à une centrale d'alarme. Un relevé visuel est noté chaque matin."]),
        ("3. Alarme", ["En cas d'alarme, le contenu est transféré dans une enceinte de secours. Les échantillons exposés hors plage plus de 2 heures sont signalés au biologiste, qui décide de leur utilisation."]),
    ]},
    {"code": "LG-ADM-001", "titre": "Organisation des secteurs du laboratoire", "sections": [
        ("1. Secteurs", ["Le laboratoire d'exemple comprend six secteurs : réception-tri, biochimie, hématologie-hémostase, immuno-hématologie, microbiologie et biologie moléculaire."]),
        ("2. Responsabilités", ["Chaque secteur a un biologiste responsable et un technicien référent. Les procédures du secteur sont rédigées par le référent et approuvées par le biologiste."]),
        ("3. Polyvalence", ["Les technologues de réception sont formés aux règles pré-analytiques de tous les secteurs."]),
    ]},
    {"code": "LG-ADM-002", "titre": "Gestion documentaire", "sections": [
        ("1. Versions", ["Chaque document porte un code, un numéro de version et une date d'application. Seule la version en vigueur s'applique."]),
        ("2. Documents archivés", ["Les versions remplacées sont archivées pendant 10 ans et portent la mention ARCHIVÉ. Elles ne doivent plus être utilisées pour la pratique."]),
        ("3. Révision", ["Chaque document est relu au moins tous les 3 ans, ou plus tôt en cas de changement de pratique."]),
    ]},
]

# --- Anciennes versions ARCHIVÉES (piège : valeurs périmées) ------------------
ARCHIVE = ("DOCUMENT ARCHIVÉ – version annulée et remplacée. Ne plus appliquer. "
           "Voir la version en vigueur.")
ARCHIVES = [
    {"code": "LG-ARC-003", "titre": "Stabilité des échantillons et ajout d'analyses (version 0 ARCHIVÉE, remplacée par LG-PRE-003)",
     "archive": True, "sections": [
        ("1. Principe", ["Document archivé. Un ajout d'analyse est accepté si le délai ci-dessous n'est pas dépassé."]),
        ("2. Délais maximum d'ajout (version archivée)", [
            "Potassium : 4 heures. Glucose : 24 heures. Créatinine : 3 jours. CRP : 3 jours. Ferritine : 5 jours. TSH : 3 jours. Transaminases : 2 jours.",
        ]),
    ]},
    {"code": "LG-ARC-004", "titre": "Hémostase : conformité des échantillons (version 0 ARCHIVÉE, remplacée par LG-PRE-004)",
     "archive": True, "sections": [
        ("1. Remplissage (version archivée)", ["Tolérance de remplissage : 80 % du volume nominal."]),
        ("2. Délais (version archivée)", ["TP / INR : 8 heures. TCA : 2 heures."]),
    ]},
]
