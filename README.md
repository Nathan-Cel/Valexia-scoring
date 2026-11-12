# Valexia scoring engine

Moteur d'analyse financière du projet VALEXIA (Clinique de l'IA, PGE3) : à partir des bilans PDF d'une entreprise,
il extrait la liasse fiscale, calcule 66 ratios financiers et, à terme, produit le VALEXIA score et une recommandation.

## Structure

| Dossier / fichier | Rôle |
|---|---|
| `module_extraction/` | Lit les formulaires DGFiP 2050 à 2053 et quelques lignes des annexes 2054 à 2059-E (régime réel normal), ou 2033-A, B, C et E (régime simplifié), d'un PDF et les convertit en JSON (un fichier par exercice). |
| `module_ratios/` | Les 66 ratios du catalogue VALEXIA, une fonction par ratio, avec la traçabilité de chaque donnée. |
| `pipeline.ipynb` | Pipeline étape par étape : extraction, puis calcul des ratios dans un DataFrame. |
| `testing_doc/` | PDF de test (ENTREPRISE-A, exercices 2022 et 2023). |
| `output/` | CSV de ratios générés par la pipeline. |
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
- [x] Extraction du régime simplifié 2033-A / B / C / E (non testée : aucun PDF 2033 avec couche texte disponible)
- [ ] VALEXIA score et recommandation finale
