# Valexia scoring engine

Moteur d'analyse financière du projet VALEXIA (Clinique de l'IA, PGE3) : à partir des bilans PDF d'une entreprise,
il extrait la liasse fiscale, calcule 66 ratios financiers, le VALEXIA score, les alertes de risque et une recommandation.

## Structure

| Dossier / fichier | Rôle |
|---|---|
| `module_extraction/` | Lit les formulaires DGFiP 2050 à 2053 et quelques lignes des annexes 2054 à 2059-E (régime réel normal), ou 2033-A, B, C et E (régime simplifié), d'un PDF et les convertit en JSON (un fichier par exercice). |
| `module_ratios/` | Les 66 ratios du catalogue VALEXIA, une fonction par ratio, avec la traçabilité de chaque donnée. |
| `module_controles/` | Contrôles comptables de chaque liasse : totaux et sous-totaux, résultat, brut − amortissements = net, cohérence avec la liasse N-1 (2058-C), doublons ; et la série des 3 derniers exercices : tous présents, même entreprise (SIREN), comparables (12 mois, même date de clôture, même régime). Les écarts sont signalés dans l'interface. |
| `module_score/` | VALEXIA score annuel et sur 3 ans, Trend Indicator, Confidence Score, versions des poids, AHP. |
| `module_risques/` | Risk Engine : alertes Critical, Major et Warning. |
| `module_valorisation/` | Valorisation approfondie et faisabilité du financement de la reprise. |
| `module_rapport/` | Brique IA : rapport financier utilisateur rédigé par un modèle de langage (fournisseur au choix) à partir des calculs. |
| `benchmark/` | Golden Dataset synthétique et analyse de sensibilité. |
| `documentation/` | Documentation technique (architecture, méthode, ratios, API, licences, limites). |
| `decisions.md` | Choix faits sans validation de l'équipe, à revoir ensemble. |
| `app/` | Interface locale : une entreprise par entrée, dépôt des PDF, tableau de bord (API FastAPI + React). |
| `pipeline.ipynb` | Pipeline étape par étape : extraction, puis calcul des ratios dans un DataFrame. |
| `tests/` | Tests (pytest) : unitaires sur chaque module et intégration sur les PDF de `testing_doc/`. |
| `testing_doc/` | Liasses de test anonymisées (Entreprise A, exercices 2022 et 2023) : seuls les formulaires lus par l'extracteur sont gardés, nom, adresse et SIRET sont fictifs. |
| `output/` | CSV de ratios produits par la pipeline, qui servent de référence aux tests d'intégration. |
| `choses_manquantes_bdd.md` | Données encore absentes et ratios qu'elles bloquent. |

## Installation

`pdftotext` (paquet `poppler-utils`) est nécessaire pour lire les PDF :

```bash
sudo apt install poppler-utils
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name valexia --display-name "Python (valexia)"
```

Dans VS Code, ouvrir `pipeline.ipynb` et choisir le noyau **Python (valexia)**.

## Utilisation

### Interface locale

```bash
bash app/run.sh        # construit l'interface au besoin, puis ouvre http://localhost:8000
```

Node.js est nécessaire pour la première construction. Chaque entrée de la barre latérale est une entreprise :
on y dépose ses bilans PDF (reconnus par SIRET, exercice N-1 relié automatiquement) et on obtient le tableau de bord
(chiffres clés, graphiques, 66 ratios avec leur traçabilité, liasse extraite, saisie de PRIX / WACC / FCF_PREV,
export CSV). Chaque terme financier est cliquable (définition, valeur, calcul) ;
définitions, seuils d'appréciation et familles sont dans `module_ratios/glossaire.py` (proposition à valider).
Le thème Material 3 Expressive est généré par `node app/frontend/scripts/gen-theme.mjs`. Les données restent dans `app/data/` (non versionné).

Le bouton **Rapport IA** rédige le rapport financier utilisateur (`module_rapport`) avec le modèle de son choix et l'ouvre dans une fenêtre : chaque chiffre y est cliquable jusqu'à sa source dans la liasse. Il se télécharge ensuite (Markdown) ou s'imprime en PDF.
Avant `bash app/run.sh`, définir le modèle (`fournisseur/modèle`) et la clé du fournisseur :

```bash
export VALEXIA_LLM_MODEL="anthropic/claude-opus-5-5"   # ou openai/…, mistral/…, gemini/…, groq/…, openrouter/…, ollama/…
export VALEXIA_LLM_API_KEY="..."                      # inutile pour Ollama (modèle local)
```

Voir `documentation/rapport-ia.md`. Chaque génération est un appel payant (sauf modèle local).

Pour développer l'interface : `.venv/bin/python -m uvicorn app.backend.main:app --port 8000` dans un terminal et
`npm run dev` dans `app/frontend/` (rechargement à chaud).

### Pipeline complète

Exécuter toutes les cellules de `pipeline.ipynb`. Pour chaque PDF de `testing_doc/`, elle produit :

- `bilans` (variable) : la liasse extraite de chaque PDF, un dict par exercice ;
- `output/ratios_<entreprise>_<exercice>.csv` : les 66 ratios avec leur valeur, leur statut et leur formule.

### Extraction seule

```bash
python3 module_extraction/extract.py testing_doc            # tout un dossier
python3 module_extraction/extract.py <fichier.pdf>            # un seul PDF (JSON affiché, aucun fichier écrit)
```

### Depuis Python

```python
from module_extraction import extract_folder
from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent

bilans = extract_folder("testing_doc")
bilan = bilans[-1]
precedent = trouver_precedent(bilan, bilans)   # liasse N-1 de la même entreprise, ou None
resultats = calculer_tout(donnees_depuis_liasse(bilan, precedent), params={"PRIX": 900_000})
```

### Tests

```bash
.venv/bin/python -m pytest          # Windows : .venv\Scripts\python -m pytest
```

Les tests unitaires n'ont besoin ni de PDF ni de `pdftotext` : ils utilisent une entreprise fictive aux montants
ronds (`tests/conftest.py`) dont chaque ratio a été recalculé à la main.

Les tests d'intégration (`tests/test_integration_entreprise_a.py`, SCRUM-78) font tourner toute la chaîne sur les PDF
ENTREPRISE-A : extraction, N-1, 66 ratios et score. Ils comparent l'extraction à des montants relevés à l'œil sur le PDF
et les ratios aux CSV de `output/`. Ils ont besoin de poppler ; sans lui, ils sont ignorés (`skipped`).

```bash
.venv/bin/python -m pytest -m integration       # seulement les tests d'intégration
```

Les tests tournent aussi automatiquement sur GitHub (GitHub Actions, `.github/workflows/tests.yml`) à chaque push
et sur chaque pull request : tous les tests Python avec poppler, puis le lint et le build du frontend. Une branche
dont les tests échouent (croix rouge sur GitHub) ne doit pas être fusionnée. Chaque nouvelle fonctionnalité arrive
avec ses tests.

Sous Windows, installer poppler depuis [poppler-windows](https://github.com/oschwartz10612/poppler-windows/releases)
et ajouter son dossier `Library\bin` au PATH. Le `pdftotext` fourni avec Git (xpdf) ne connaît pas `-bbox` : dans
Git Bash, le dossier de poppler doit passer avant `/mingw64/bin`.

## Fonctionnement

- **Extraction** : chaque ligne des formulaires de la liasse a un code fixe (ex. `FL` = chiffre d'affaires net), donc
  le résultat ne dépend pas du logiciel comptable qui a produit le PDF. Chaque fichier est daté (`exercice`,
  `date_cloture`, `duree_mois`).
- **N-1** : les exercices d'une même entreprise sont rattachés par SIRET et date de clôture ; la liasse de l'année
  précédente fournit les données N-1 (croissance, variation du BFR...).
- **Données manquantes** : une donnée absente n'est jamais remplacée par 0 ; le ratio sort en `status = "missing"`
  avec la donnée en cause. Voir `choses_manquantes_bdd.md`.

## État d'avancement

- [x] Extraction de la liasse 2050-2053
- [x] Calcul des 66 ratios, données N-1 multi-exercices
- [x] Extraction des annexes 2054 / 2057 / 2058-C / 2059-E (investissements, échéances, dividendes, effectif)
- [x] Interface locale (`app/`)
- [x] Tests unitaires (SCRUM-77) et tests d'intégration sur les PDF ENTREPRISE-A (SCRUM-78)
- [x] Contrôles comptables automatiques (SCRUM-92), à l'arrondi de la liasse près (0,5 € par montant)
- [x] Import et vérification des 3 derniers exercices (SCRUM-93) : exercices manquants, même entreprise, comparabilité
- [x] Extraction du régime simplifié 2033-A / B / C / E (tests unitaires sur des données simulées ; pas encore de PDF 2033 réel avec couche texte ; pas encore dans l'interface)
- [x] VALEXIA score annuel et global sur 3 exercices (SCRUM-95), poids versionnés et atelier AHP (SCRUM-96)
- [x] EBE retraité semi-automatique (SCRUM-97)
- [x] Trend Indicator (SCRUM-98) et Risk Engine (SCRUM-99)
- [x] Rapport IA, fournisseur au choix, export PDF (SCRUM-100)
- [x] Golden Dataset et analyse de sensibilité (SCRUM-101), documentation technique (SCRUM-102)
- [x] Valorisation et faisabilité du financement (SCRUM-106)
- [ ] Lecture du crédit-bail (renvois HP et YQ) et retraitement automatique de l'EBE et de la dette
- [ ] Version du score conservée dans chaque dossier
- [ ] Benchmark sur dix entreprises réelles, seuils par secteur (SCRUM-105)
