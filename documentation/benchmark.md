# Golden Dataset, benchmark et analyse de sensibilité (SCRUM-101)

## Liasses réelles disponibles

12 PDF fournis (hors situations intermédiaires). 6 exercices sont lisibles par le moteur : ENTREPRISE-A 2022 à 2025 et
ENTREPRISE-B 2024 et 2025. Les autres n'ont pas de liasse 2050-2053 (pages de l'expert-comptable seulement, ou liasse
absente du PDF) : voir `possibility.md`.

**Exactitude de l'extraction** : ENTREPRISE-A 2022 et 2023 sont comparés à 66 montants et 10 lignes d'actif relevés à
l'œil, et aux CSV de référence (`tests/test_integration_entreprise_a.py`) : aucun écart. Les 4 autres exercices passent
tous les contrôles comptables (SCRUM-92) mais n'ont pas de valeurs de référence relevées à la main.

| Entreprise | Exercice | Score (0.2.0) |
|---|---:|---:|
| ENTREPRISE-A | 2022 | 78,9 (B) |
| ENTREPRISE-A | 2023 | 64,9 (C) |
| ENTREPRISE-A | 2024 | 48,7 (D) |
| ENTREPRISE-A | 2025 | 36,1 (D) |
| ENTREPRISE-B | 2024 | 40,0 (D) |
| ENTREPRISE-B | 2025 | 84,4 (A) |

**Benchmark 10** : il manque 8 entreprises réelles, idéalement avec 3 exercices chacune et les profils ci-dessous.

## Golden Dataset synthétique

`benchmark/golden.py` : une entreprise fictive par profil demandé, sur 3 exercices, aux comptes cohérents
(bilan équilibré, résultat cohérent). Le comportement attendu est vérifié par `tests/test_golden.py`.
Rejouer : `python -m benchmark.golden`.

| Profil | Scores | Classe | Global | Tendance | Alertes graves |
|---|---|---|---:|---|---|
| Saine | 91 / 90 / 91 | A | 90,9 | Amélioration modérée | — |
| Croissance | 84 / 91 / 94 | A | 91,3 | Amélioration significative | — |
| Endettée | 68 / 50 / 50 | C | 50,0 | Stabilité | Dette > 6 ans d'EBE |
| Tension de trésorerie | 69 / 40 / 28 | E | 28,0 | Dégradation significative | Crise de trésorerie |
| Dégradation | 91 / 56 / 29 | E | 28,8 | Dégradation significative | EBE et CAF négatifs, CA en baisse continue |
| Redressement | 35 / 50 / 86 | A | 64,9 | Amélioration significative | — |
| Données incomplètes | 84 | A | 83,8 | — | — (complétude 0,59 : indicatif) |

Le scoring est déterministe : deux calculs du même dossier donnent le même résultat (testé).

## Analyse de sensibilité

`python -m benchmark.sensibilite [PDF ou dossiers]` : 25 exercices (19 synthétiques, 6 réels).

| Variation | Écart moyen | Écart max | Changements de classe |
|---|---:|---:|---:|
| Poids d'une famille ± 5 points (la plus influente : Point mort) | 0,4 à 1,4 | 3,9 | 0 à 4 |
| Bornes de tous les ratios resserrées / élargies de 10 % | 0,5 / 0,6 | 1,3 | 1 / 0 |
| Limites des classes − 2 / + 2 points | 0 | 0 | 3 / 5 |

Le score est peu sensible aux poids et aux bornes (moins de 4 points). La classe l'est davantage : les dossiers
proches d'une limite changent de classe pour 2 points. Il faut donc toujours lire la classe avec le score.
Point mort est la famille la plus sensible parce que ± 5 points font plus que doubler ou annuler son poids de 4.
