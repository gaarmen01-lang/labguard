# Labguard – prototype de chatbot pré-analytique

Chatbot web qui répond aux questions du personnel du laboratoire (conformité d'un tube,
délai d'ajout d'une analyse, transport…) **uniquement à partir des documents du labo**,
en citant le document, la page et la section. Si l'information n'y est pas, il répond
clairement : « Je ne trouve pas l'information dans les documents du laboratoire. »

> ⚠️ Les 10 PDF du dossier `docs/` sont **fictifs** (valeurs inventées). Ne pas les utiliser en pratique.

## Lancer (Windows, Mac ou Linux, Python 3.10+)

```bash
pip install -r requirements.txt
python app.py
```
Puis ouvrir http://localhost:8000

## En ligne (Vercel)

Le dépôt se déploie tel quel sur Vercel : `api/index.py` réutilise le serveur de `app.py`
comme fonction Python, et `vercel.json` y envoie toutes les adresses.

- Sans variable d'environnement, le site tourne en **mode hors ligne** : aucun appel à une IA, aucun coût.
- Pour activer le mode Claude, ajouter `ANTHROPIC_API_KEY` dans les variables du projet Vercel, puis redéployer.
  ⚠️ Le site est public : n'importe qui pourrait alors poser des questions sur ton compte.
  Avant d'ajouter une clé, activer une protection d'accès (Vercel Authentication ou mot de passe)
  et fixer une limite de dépense chez Anthropic.

## Espace admin

Le bouton **Admin** (en haut à droite) ouvre l'espace admin après un mot de passe.
L'admin voit la liste des documents, ajoute des PDF (glisser-déposer, 4 Mo maximum, texte
obligatoire : pas de scan) et supprime ceux qu'il a ajoutés. Les 10 documents d'exemple
sont livrés avec le code et ne peuvent pas être supprimés depuis le site.
Un utilisateur simple ne voit que le chat ; la source s'ouvre quand il clique sur un numéro [1].

Variables à définir dans Vercel (Settings → Environment Variables), puis redéployer :

| Variable | Rôle |
|---|---|
| `ADMIN_PASSWORD` | Mot de passe de l'espace admin. Sans elle, l'admin est désactivé. |
| `BLOB_READ_WRITE_TOKEN` | Ajoutée automatiquement quand un stockage **Vercel Blob privé** est relié au projet. Sans elle, l'ajout de documents est désactivé en ligne (le disque de Vercel est effacé à chaque redémarrage). |
| `ANTHROPIC_API_KEY` | Optionnelle : active le mode Claude. |

En local, les documents ajoutés vont dans le dossier `uploads/`.

À côté des PDF, `_index.json` garde le texte déjà extrait. Une nouvelle instance du site lit ce seul
fichier au démarrage, puis vérifie toutes les 5 minutes s'il a changé (lecture des métadonnées).
Un document ajouté est donc visible tout de suite sur l'instance qui l'a reçu, et en 5 minutes au plus
sur les autres. Coût Vercel Blob : environ 3 opérations « avancées » par ajout (2 000 gratuites par mois
en Hobby), et 1 opération « simple » par vérification (10 000 gratuites par mois).
Fonctions et stockage sont à Francfort (`fra1`).
Sécurité : session admin par cookie signé (8 h, HttpOnly, SameSite=Strict), 5 essais de mot de passe
par 10 minutes et par adresse IP, en-tête `X-Labguard` exigé sur les actions admin.

## Deux modes

| Mode | Quand | Ce qu'il fait |
|---|---|---|
| **Hors ligne** (par défaut) | aucune clé API | Retrouve les phrases pertinentes des documents et les affiche telles quelles avec leur source. Gratuit, rien ne sort de l'ordinateur. Ne raisonne pas. |
| **Claude** (recommandé) | clé API Anthropic configurée | Claude lit les passages trouvés et rédige une réponse courte avec un verdict en couleur (Conforme, Non conforme, Ajout possible, Ajout refusé, Autorisé, Interdit, À vérifier, Information absente) et des citations [1], [2]. Il ne peut utiliser que ces passages. |

Activer le mode Claude : `ant auth login` (ou définir `ANTHROPIC_API_KEY`), puis relancer `python app.py`.
Forcer le mode hors ligne : `LABGUARD_OFFLINE=1 python app.py`.
En mode Claude, la question et les passages trouvés sont envoyés à l'API Anthropic : à valider avec le labo avant d'y mettre de vrais documents.

## Fichiers
- `generate_docs.py` : crée les 10 PDF fictifs dans `docs/` (déjà générés ; nécessite `pip install -r requirements-dev.txt`).
- `api/index.py`, `vercel.json` : déploiement Vercel.
- `rag.py` : lecture des PDF, découpage par section, recherche (BM25, hybride, reranking), réponse.
- `app.py` : serveur web (bibliothèque standard Python) et espace admin.
- `stockage.py` : stockage des documents ajoutés (Vercel Blob ou dossier local).
- `static/index.html` : interface (thème sombre) : chat à gauche, et à droite la page du document
  source avec le passage surligné. Cliquer sur une réponse ou sur un numéro [1], [2] change la source affichée.
- `designs/` : les 3 maquettes proposées (le design 3 a été retenu).
- `test_questions.py` : 12 questions de test (dont 4 sans réponse dans les documents).
- `evaluation.py`, `eval_questions.py` : évaluation automatique (73 questions, voir plus bas).

## Ajouter ses propres documents
Déposer des PDF dans `docs/` et relancer. Le découpage suppose des titres de section
numérotés (« 1. Objet », « 2. Tubes… »). Les PDF scannés (images) ne sont pas lus.

## Limites connues du mode hors ligne
- Il ne fait pas de déduction : « tube rempli à moitié » ne sera pas rapproché de « au moins 90 % ».
- Un mot présent dans un autre contexte peut produire des extraits hors sujet
  (ex. « lithium » trouvé dans « héparine de lithium »). Les extraits sont affichés bruts, à lire.

## Recherche et évaluation

**Recherche.** Trois modes (variable `LABGUARD_RECHERCHE`) :

| Mode | Ce qu'il fait |
|---|---|
| `bm25` | Mots exacts (BM25), avec synonymes du labo et correction des fautes (« potasium » → potassium, « coag » → coagulation). Défaut. |
| `hybride` | BM25 + recherche par vecteurs, fusionnés (Reciprocal Rank Fusion). |
| `hybride+rerank` | Hybride, puis les 10 meilleurs passages sont re-triés en les lisant en entier. Défaut si Voyage est activé. |

**Voyage AI est désactivé depuis le 22/12/2026** : sur les 154 questions de test, il classait mieux les sources
(1re source 68 % contre 60 %) sans donner plus de bonnes réponses (85 % contre 84 %). Le code reste en place :
pour le réactiver, définir `LABGUARD_VOYAGE=oui` en plus de `VOYAGE_API_KEY`. Sans `LABGUARD_VOYAGE`, aucun
texte n'est envoyé à Voyage, même si la clé existe.

Activé, Voyage fournit de vrais vecteurs sémantiques (`voyage-4`) et le reranking `rerank-3`. La clé se crée dans MongoDB Atlas (AI Model APIs → Model API Keys) ;
le code essaie `ai.mongodb.com` puis `api.voyageai.com` (anciennes clés). `LABGUARD_VOYAGE_URL` force l'adresse.
Les vecteurs des documents sont gardés dans le stockage (`_vecteurs.json`) : seuls les passages
nouveaux sont recalculés. Si Voyage limite le débit (compte sans moyen de paiement), le calcul
s'arrête, le site reste en BM25 et reprend au démarrage suivant ou via `/api/voyage/indexer`.
`/api/etat` montre la recherche utilisée et la progression des vecteurs (aussi visible dans l'espace admin).
Pour mesurer le site en ligne : `python corpus/evaluer_en_ligne.py https://armeng-labguard.vercel.app`
(ou ouvrir `/api/evaluation?jeu=nouveaux&debut=0` : le site se pose les questions de test par 20). Sans clé, des vecteurs locaux (fragments de mots) et un reranking local
sont utilisés ; ils n'améliorent pas les résultats sur nos questions, d'où le défaut `bm25`.
En cas de panne de Voyage, le site repasse automatiquement en local.

**Évaluation.** `python evaluation.py --tout --comparer` mesure, pour chaque mode : le rang du bon passage
(Top 1, Top 3, MRR), les réponses justes / à côté / manquées, les « je ne sais pas » corrects, les inventions
et la fidélité des extraits aux PDF. Deux jeux : principal (47 questions) et contrôle (26 questions).

## Corpus de test : 100 PDF fictifs

`corpus/pdf/` contient 100 documents **fictifs** pour tester Labguard à plus grande échelle
(depuis le 16/12, ce sont eux que le site charge ; `docs/` garde les 10 d'origine pour `evaluation.py` sans `--corpus`) :

- les 10 documents d'origine ;
- 55 fiches analyses (`LG-ANA-001` à `055`), toutes sur le même modèle (tube, stabilité, délai d'ajout, refus…) ;
- 26 procédures (`LG-PRE-011` à `036`) : centrifugation, hémocultures, pédiatrie, cathéter, urgences, tableaux, glossaire, FAQ ;
- 7 documents qualité/organisation hors sujet (`LG-QUA`, `LG-ADM`) ;
- 2 anciennes versions **archivées** aux valeurs périmées (`LG-ARC`) : piège volontaire.

Regénérer : `python corpus/generer_corpus.py`. Évaluer : `python evaluation.py --corpus` (`--detail` pour chaque question).
Les questions sur les nouveaux documents sont dans `corpus/questions_corpus.py` (69 avec réponse, 12 sans réponse, 4 pièges « archive »).
