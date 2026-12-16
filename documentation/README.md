# Documentation technique VALEXIA

Installation et utilisation : `README.md` à la racine du dépôt.

| Document | Contenu |
|---|---|
| [score.md](score.md) | Méthode du VALEXIA score annuel et pluriannuel, Confidence Score, EBE retraité |
| [ponderations.md](ponderations.md) | Versions des poids, outil de comparaison, AHP |
| [tendance-et-risques.md](tendance-et-risques.md) | Trend Indicator et règles du Risk Engine |
| [rapport-ia.md](rapport-ia.md) | Brique IA et rapport utilisateur |
| [benchmark.md](benchmark.md) | Golden Dataset, résultats réels, analyse de sensibilité |
| [ratios.md](ratios.md) | Les 66 ratios : formule, unité, priorité, notation (généré) |
| [donnees.md](donnees.md) | Dictionnaire des données : liasse, agrégats, paramètres (généré) |
| [limites.md](limites.md) | Limites et dette technique |
| [../decisions.md](../decisions.md) | Choix faits sans validation, à revoir |

`ratios.md` et `donnees.md` se régénèrent avec `python documentation/generer.py` ; un test échoue s'ils ne sont
plus à jour.

## Architecture

Principe : le moteur calcule, l'IA interprète, les sources justifient, l'humain décide.

```
PDF de liasse ──► module_extraction ──► liasse (dict par exercice, avec la page de chaque ligne)
                                            │
                  module_controles ◄────────┤ contrôles comptables, série des 3 derniers exercices
                                            ▼
                  module_ratios ──► 66 ratios (valeur, statut, données utilisées), EBE retraité
                                            │
                  module_score ◄────────────┤ score annuel, score global 3 ans, tendance, Confidence Score
                  module_risques ◄──────────┤ alertes Critical / Major / Warning
                                            ▼
                  module_rapport ──► rapport utilisateur rédigé par un modèle de langage à partir des seuls faits calculés
                                            │
                  app/ ─────────────────────┘ API FastAPI (backend) + interface React (frontend), base SQLite locale
```

| Module | Rôle | Point d'entrée |
|---|---|---|
| `module_extraction` | Lecture des formulaires 2050-2053, annexes, régime simplifié 2033 (`pdftotext -bbox`) | `extract_bilan(pdf)` |
| `module_controles` | Contrôles comptables et contrôle de la série d'exercices | `controler`, `verifier_exercices` |
| `module_ratios` | Données, agrégats, 66 ratios versionnés, liaison N-1, EBE retraité | `calculer_tout`, `donnees_depuis_liasse` |
| `module_score` | Score, versions des poids, score global, tendance, Confidence Score, AHP, comparaison | `calculer_score` |
| `module_risques` | Risk Engine | `detecter` |
| `module_rapport` | Brique IA | `faits_depuis_vue`, `generer` |
| `module_valorisation` | Valorisation approfondie (VE, multiples, VAN détaillée) et faisabilité du financement | `valorisation`, `financement` |
| `benchmark` | Golden Dataset et sensibilité | `python -m benchmark.golden` |
| `app/backend` | API, base SQLite (`app/data/`, non versionnée), surlignage dans le PDF | `app.backend.main:app` |
| `app/frontend` | Interface React : Synthèse, Comparatif, ratios, liasse, hypothèses, EBE retraité | `npm run build` |

Toutes les fonctions de calcul sont pures (sans base ni réseau) et testées dans `tests/` (pytest), à chaque push
par GitHub Actions.

## API

Documentation interactive générée par FastAPI : `http://localhost:8000/docs` une fois l'interface lancée.

| Route | Rôle |
|---|---|
| `GET /api/companies`, `GET /api/companies/{id}` | Liste des entreprises ; analyse complète d'une entreprise |
| `POST /api/upload` | Dépôt de PDF (rattachés à l'entreprise par SIREN) |
| `PATCH`, `DELETE /api/companies/{id}`, `POST …/restore` | Nom et hypothèses (prix, WACC, flux prévisionnels, plan de financement) ; suppression réversible |
| `DELETE /api/exercises/{id}`, `POST …/restore` | Suppression réversible d'un exercice |
| `PATCH /api/exercises/{id}/overrides` | Saisie manuelle d'une donnée, avec historique |
| `POST /api/exercises/{id}/retraitements`, `PATCH`, `DELETE /api/retraitements/{id}` | Retraitements de l'EBE |
| `GET /api/exercises/{id}/locate`, `…/highlight`, `…/pages/{n}.png`, `…/pdf` | Traçabilité jusqu'au PDF |
| `GET /api/companies/{id}/export.csv` | Rapport technique : les 66 ratios de chaque exercice |
| `POST /api/companies/{id}/rapport` | Rapport utilisateur rédigé par IA |
| `GET /api/glossaire`, `GET /api/health` | Définitions ; état du serveur et de `pdftotext` |

## Dépendances et licences

| Dépendance | Version | Licence | Usage |
|---|---|---|---|
| poppler-utils (`pdftotext`) | 25.03 | GPL-2.0 | Lecture des PDF, appelé comme programme externe |
| pandas | 3.1 | BSD-3-Clause | Pipeline (notebook) |
| fastapi, pydantic | 0.164, 2.14 | MIT | API, sortie structurée du rapport IA |
| uvicorn | 0.54 | BSD-3-Clause | Serveur |
| python-multipart | 0.0.34 | Apache-2.0 | Dépôt de fichiers |
| rapidfuzz | 3.14 | MIT | Retrouver une donnée dans le PDF (traçabilité) |
| openai | 3.71 | Apache-2.0 | Client « chat completions » du rapport IA (tout fournisseur compatible) |
| reportlab | 5.1 | BSD-3-Clause | Rapport IA en PDF |
| pytest | 9.2 | MIT | Tests |
| ipykernel, nbconvert | 7.4, 7.17 | BSD-3-Clause | Notebook |
| react, react-dom | 19.3 | MIT | Interface |
| @material/material-color-utilities | 0.4 | Apache-2.0 | Thème Material 3 |
| polices Google Sans Flex, Material Symbols | 5.3 | OFL-1.1 | Typographie et icônes |
| vite, @vitejs/plugin-react, oxlint | 8.3, 6.3, 1.93 | MIT | Construction et lint |
| typescript | 7.0 | Apache-2.0 | Typage |

Aucune licence ne bloque un usage commercial. poppler (GPL) n'est pas lié au code, seulement exécuté.
