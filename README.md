# VALEXIA

Moteur d'analyse financière et de scoring du projet VALEXIA (Clinique de l'IA, PGE3). À partir des liasses fiscales PDF d'une PME, le moteur :

1. extrait la liasse (formulaires DGFiP, régime réel normal ou simplifié) ;
2. contrôle sa cohérence comptable et celle des 3 derniers exercices ;
3. calcule 66 ratios financiers, chacun relié aux lignes de la liasse qu'il utilise ;
4. en tire le VALEXIA score, le Trend Indicator, les alertes du Risk Engine et une valorisation ;
5. fait rédiger par un modèle de langage un rapport dont chaque chiffre renvoie à sa source.

Le principe : le moteur calcule, l'IA interprète, les sources justifient, l'humain décide. Aucun chiffre n'est produit
par le modèle de langage : il ne reçoit que des résultats déjà calculés, et ses chiffres sont vérifiés.

## Sommaire

- [Aperçu](#aperçu)
- [Démarrage rapide](#démarrage-rapide)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Tests](#tests)
- [Organisation du dépôt](#organisation-du-dépôt)
- [Fonctionnement](#fonctionnement)
- [Documentation](#documentation)
- [État d'avancement](#état-davancement)

## Aperçu

Captures faites sur les liasses de test anonymisées de `testing_doc/`.

**Tableau de bord** : VALEXIA score, notes par famille, tendance et alertes.

![Tableau de bord](documentation/captures/tableau-de-bord.png)

**Détail d'un ratio** : formule, données utilisées, seuils, source et historique.

![Détail d'un ratio](documentation/captures/ratio-tracabilite.png)

**Retour au PDF** : chaque montant est surligné à sa place dans la liasse.

![Montant surligné dans le PDF](documentation/captures/pdf-source.png)

**Comparatif** : les ratios exercice par exercice, avec leur variation.

![Comparatif des exercices](documentation/captures/comparatif.png)

## Démarrage rapide

```bash
git clone https://github.com/Nathan-Cel/Valexia-scoring.git
cd Valexia-scoring
sudo apt install poppler-utils                 # pdftotext, pour lire les PDF
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
bash app/run.sh                                 # ouvre http://localhost:8000
```

Cliquer sur **Nouvelle entreprise** dans la barre latérale, puis y déposer les deux liasses de `testing_doc/`.

## Installation

| Outil | Rôle | Version testée |
|---|---|---|
| Python | moteur, API, tests | 3.13 |
| poppler (`pdftotext`) | lecture des PDF avec la position de chaque mot | poppler-utils |
| Node.js | construction de l'interface (une seule fois) | 24 |

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name valexia --display-name "Python (valexia)"   # pour le notebook
```

**Windows** : installer poppler depuis [poppler-windows](https://github.com/oschwartz10612/poppler-windows/releases)
et ajouter son dossier `Library\bin` au PATH. Le `pdftotext` livré avec Git (xpdf) ne connaît pas l'option `-bbox` :
dans Git Bash, le dossier de poppler doit passer avant `/mingw64/bin`. Les commandes s'écrivent `.venv\Scripts\python`
au lieu de `.venv/bin/python`.

## Utilisation

### Interface locale

```bash
bash app/run.sh          # PORT=8001 bash app/run.sh pour changer de port
```

Le script installe les dépendances manquantes, reconstruit l'interface si ses sources ont changé, puis lance l'API sur
`127.0.0.1`. Chaque entrée de la barre latérale est une entreprise. On y dépose ses liasses PDF : elles sont reconnues
par SIRET, et l'exercice N-1 est relié automatiquement. Le tableau de bord présente :

- les chiffres clés, les graphiques et le VALEXIA score ;
- les 66 ratios, avec pour chacun les données utilisées et la page du PDF où elles se trouvent ;
- les alertes du Risk Engine et les écarts relevés par les contrôles comptables ;
- la saisie des paramètres externes (prix de cession, WACC, flux prévisionnels) et des retraitements de l'EBE ;
- l'export CSV.

Chaque terme financier est cliquable : définition, valeur et calcul. Les définitions, seuils et familles sont dans
`module_ratios/glossaire.py`. Les données restent sur le poste, dans `app/data/` (non versionné).

### Rapport IA

Le bouton **Rapport IA** rédige le rapport financier destiné à l'utilisateur. Le fournisseur est au choix (OpenAI,
Anthropic, Mistral, Gemini, Groq, OpenRouter, DeepSeek, ou un modèle local avec Ollama). Le définir avant de lancer
l'interface :

```bash
export VALEXIA_LLM_MODEL="openai/gpt-5"        # fournisseur/modèle, ex. mistral/…, groq/…, ollama/…
export VALEXIA_LLM_API_KEY="..."              # inutile pour Ollama
bash app/run.sh
```

Pour un autre service compatible avec l'API OpenAI : `VALEXIA_LLM_BASE_URL="https://…/v1"`. Chaque génération est
un appel payant, sauf avec un modèle local. Le rapport se télécharge en Markdown ou s'imprime en PDF. Détails et
limites : `documentation/rapport-ia.md`.

### Notebook

`pipeline.ipynb` (noyau **Python (valexia)**) déroule la chaîne étape par étape sur les PDF de `testing_doc/` et
écrit `output/ratios_<entreprise>_<exercice>.csv`, qui servent de référence aux tests d'intégration.

### Ligne de commande

```bash
.venv/bin/python module_extraction/extract.py testing_doc       # tout un dossier
.venv/bin/python module_extraction/extract.py <fichier.pdf>       # un PDF : JSON affiché, aucun fichier écrit
```

### Depuis Python

```python
from module_extraction import extract_folder
from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent

bilans = extract_folder("testing_doc")
bilan = bilans[-1]
precedent = trouver_precedent(bilan, bilans)        # liasse N-1 de la même entreprise, ou None
resultats = calculer_tout(donnees_depuis_liasse(bilan, precedent), params={"PRIX": 900_000})
```

### Développement de l'interface

```bash
.venv/bin/python -m uvicorn app.backend.main:app --port 8000 --reload   # terminal 1 : API
cd app/frontend && npm install && npm run dev                           # terminal 2 : interface, rechargement à chaud
```

L'interface est en React et TypeScript (Vite). Le thème est généré par `node app/frontend/scripts/gen-theme.mjs`.

## Tests

```bash
.venv/bin/python -m pytest                    # tous les tests
.venv/bin/python -m pytest -m integration     # seulement ceux qui lisent les PDF
cd app/frontend && npm run lint && npm run build
```

- **Tests unitaires** : ils n'ont besoin ni de PDF ni de poppler. Ils utilisent une entreprise fictive aux montants
  ronds (`tests/conftest.py`), dont chaque ratio a été recalculé à la main.
- **Tests d'intégration** (`tests/test_integration_entreprise_a.py`) : ils font tourner toute la chaîne sur les
  liasses de `testing_doc/` (extraction, N-1, ratios, score). L'extraction est comparée à des montants relevés sur le
  PDF, les ratios aux CSV de `output/`. Sans poppler, ils sont ignorés.
- **API** : `tests/test_securite_api.py` vérifie que l'API locale refuse les requêtes d'un autre site.

GitHub Actions (`.github/workflows/tests.yml`) lance tous les tests Python avec poppler, puis le lint et le build de
l'interface, à chaque push et sur chaque pull request. Une branche dont les tests échouent n'est pas fusionnée, et
chaque fonctionnalité arrive avec ses tests.

## Organisation du dépôt

| Dossier / fichier | Rôle |
|---|---|
| `module_extraction/` | Lecture des formulaires 2050 à 2053 et de lignes des annexes 2054 à 2059-E (régime réel normal), ou 2033-A, B, C et E (régime simplifié). Une liasse par exercice, avec la page de chaque ligne. |
| `module_controles/` | Contrôles comptables (totaux, résultat, brut moins amortissements égal au net, cohérence avec N-1, doublons) et vérification de la série des 3 derniers exercices (présents, même SIREN, comparables). |
| `module_ratios/` | Les 66 ratios, une fonction par ratio, avec la traçabilité de chaque donnée ; glossaire ; EBE retraité. |
| `module_score/` | VALEXIA score annuel et sur 3 ans, Trend Indicator, Confidence Score, versions des poids, AHP. |
| `module_risques/` | Risk Engine : alertes Critical, Major et Warning. |
| `module_valorisation/` | Valorisation et faisabilité du financement de la reprise. |
| `module_rapport/` | Rapport IA : préparation des données, appel au modèle, vérification des chiffres, export PDF. |
| `benchmark/` | Golden Dataset synthétique et analyse de sensibilité. |
| `app/` | Interface locale : API FastAPI (`backend/`) et interface React (`frontend/`), lancées par `run.sh`. |
| `tests/` | Tests pytest, unitaires et d'intégration. |
| `testing_doc/` | Deux liasses de test anonymisées (Entreprise A, exercices 2022 et 2023) : seuls les formulaires lus par l'extracteur sont conservés ; nom, adresse et SIRET sont fictifs. |
| `output/` | CSV de ratios produits par le notebook, référence des tests d'intégration. |
| `documentation/` | Documentation technique (voir ci-dessous). |
| `decisions.md` | Choix faits sans validation de l'équipe, à revoir ensemble. |
| `choses_manquantes_bdd.md` | Données encore absentes et ratios qu'elles bloquent. |

## Fonctionnement

- **Extraction** : chaque ligne d'un formulaire DGFiP a un code fixe (ex. `FL` = chiffre d'affaires net). Le résultat
  ne dépend donc pas du logiciel comptable qui a produit le PDF. Chaque liasse est datée (`exercice`, `date_cloture`,
  `duree_mois`).
- **N-1** : les exercices d'une même entreprise sont rattachés par SIRET et date de clôture. La liasse précédente
  fournit les données N-1 (croissance, variation du BFR…).
- **Données manquantes** : une donnée absente n'est jamais remplacée par 0. Le ratio sort avec `status = "missing"`
  et le nom de la donnée en cause, et le score en tient compte dans le Confidence Score.
- **Traçabilité** : chaque ratio garde les données qu'il utilise, et chaque donnée la page et la position de sa
  ligne dans le PDF, que l'interface surligne.
- **Sécurité** : l'outil est local et mono-utilisateur. L'API n'écoute que sur `127.0.0.1` et refuse les requêtes
  envoyées depuis un autre site. Aucune donnée ne quitte le poste, sauf le rapport IA envoyé au fournisseur choisi.

## Documentation

`documentation/README.md` présente l'architecture et la liste des dépendances avec leur licence. Les autres
documents :

| Document | Contenu |
|---|---|
| `score.md` | VALEXIA score annuel et pluriannuel, Confidence Score, EBE retraité |
| `ponderations.md` | Versions des poids, outil de comparaison, AHP |
| `tendance-et-risques.md` | Trend Indicator et règles du Risk Engine |
| `rapport-ia.md` | Rapport IA : fonctionnement, choix du modèle, limites |
| `benchmark.md` | Golden Dataset et analyse de sensibilité |
| `ratios.md`, `donnees.md` | Les 66 ratios et le dictionnaire des données (générés par `python documentation/generer.py`) |
| `limites.md` | Limites connues et dette technique |

## État d'avancement

- [x] Extraction de la liasse 2050-2053 et des annexes 2054, 2057, 2058-C, 2059-E
- [x] Extraction du régime simplifié 2033 (testée sur données simulées, pas encore dans l'interface)
- [x] 66 ratios avec données N-1 ; EBE retraité semi-automatique (SCRUM-97)
- [x] Contrôles comptables (SCRUM-92) et vérification des 3 derniers exercices (SCRUM-93)
- [x] VALEXIA score annuel et sur 3 ans (SCRUM-95), poids versionnés et AHP (SCRUM-96)
- [x] Trend Indicator (SCRUM-98) et Risk Engine (SCRUM-99)
- [x] Rapport IA multi-fournisseurs avec export PDF (SCRUM-100)
- [x] Golden Dataset et analyse de sensibilité (SCRUM-101), documentation technique (SCRUM-102)
- [x] Valorisation et faisabilité du financement (SCRUM-106)
- [x] Interface locale, tests unitaires (SCRUM-77) et d'intégration (SCRUM-78), intégration continue
- [ ] Lecture du crédit-bail (renvois HP et YQ) et retraitement automatique de l'EBE et de la dette
- [ ] Version du score conservée dans chaque dossier
- [ ] Benchmark sur dix entreprises réelles et seuils par secteur (SCRUM-105)
