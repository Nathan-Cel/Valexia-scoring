# Pondérations des familles et atelier AHP (SCRUM-96)

## Versions des paramètres

Les poids des familles sont versionnés dans `module_score/config.py` (`POIDS_FAMILLES`). Le score d'un dossier
peut être recalculé avec n'importe quelle version : `calculer_score(resultats, version="0.1.0")`.

| Famille | 0.1.0 (équipe) | 0.2.0 (M. Akbi, par défaut) |
|---|---:|---:|
| Solvabilité & endettement | 20 | 20 |
| Rentabilité | 15 | 12 |
| Cash & investissements | 15 | 20 |
| Marges | 12 | 10 |
| Trésorerie | 10 | 10 |
| Liquidité | 10 | 8 |
| BFR | 10 | 8 |
| Croissance & activité | 5 | 8 |
| Point mort | 3 | 4 |

## Test des nouvelles pondérations

Comparaison sur les liasses lisibles disponibles (`python -m module_score.comparer <dossier>`) :

| Entreprise | Exercice | 0.1.0 | 0.2.0 | Écart |
|---|---:|---:|---:|---:|
| ENTREPRISE-A | 2022 | 77,9 (B) | 78,9 (B) | +1,0 |
| ENTREPRISE-A | 2023 | 66,8 (B) | 64,9 (C) | −1,9 |
| ENTREPRISE-A | 2024 | 50,4 (C) | 48,7 (D) | −1,7 |
| ENTREPRISE-A | 2025 | 35,6 (D) | 36,1 (D) | +0,5 |
| ENTREPRISE-B | 2024 | 40,0 (D) | 40,0 (D) | 0,0 |
| ENTREPRISE-B | 2025 | 84,5 (A) | 84,4 (A) | −0,1 |

Les écarts restent sous 2 points. Deux exercices changent de classe : ENTREPRISE-A 2023 et 2024 sont proches d'une limite
de classe (65 et 50). ENTREPRISE-B 2024 est plafonné à 40 par le garde-fou « EBE négatif » : les poids n'y changent rien.
Six exercices ne suffisent pas à conclure : l'analyse de sensibilité est à refaire sur le Golden Dataset (SCRUM-101).

## Atelier AHP

`module_score/ahp.py` calcule les poids (vecteur propre principal) et le ratio de cohérence (CR) d'une matrice de
comparaisons deux à deux sur l'échelle de Saaty (1 à 9). CR < 0,10 : cohérence acceptable.

**Matrice de départ** pour l'atelier : chaque case est le rapport des poids 0.2.0 arrondi à l'échelle de Saaty.
À relire et corriger case par case avec M. Akbi, puis recalculer.

| | Solva | Renta | Cash | Marges | Tréso | Liqui | BFR | Crois | Pt mort |
|---|---|---|---|---|---|---|---|---|---|
| Solvabilité | 1 | 2 | 1 | 2 | 2 | 3 | 3 | 3 | 5 |
| Rentabilité | 1/2 | 1 | 1/2 | 1 | 1 | 2 | 2 | 2 | 3 |
| Cash | 1 | 2 | 1 | 2 | 2 | 3 | 3 | 3 | 5 |
| Marges | 1/2 | 1 | 1/2 | 1 | 1 | 1 | 1 | 1 | 3 |
| Trésorerie | 1/2 | 1 | 1/2 | 1 | 1 | 1 | 1 | 1 | 3 |
| Liquidité | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| BFR | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| Croissance | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| Point mort | 1/5 | 1/3 | 1/5 | 1/3 | 1/3 | 1/2 | 1/2 | 1/2 | 1 |

**Résultat** : Solvabilité 21,1 · Cash 21,1 · Rentabilité 12,0 · Marges 9,5 · Trésorerie 9,5 · Liquidité 7,7 ·
BFR 7,7 · Croissance 7,7 · Point mort 3,7. **CR = 0,008** : les poids proposés sont cohérents entre eux.

```python
from module_score.ahp import ahp
poids, cr = ahp(matrice)   # matrice : liste de 9 lignes, dans l'ordre du tableau
```

**Pendant l'atelier** : la matrice de départ est dans `documentation/atelier_ahp.csv`. On n'y remplit que le triangle
supérieur (`3`, `1/3`…), le reste est déduit. Puis :

```bash
python -m module_score.ahp documentation/atelier_ahp.csv   # poids sur 100 et CR
```

Après l'atelier : ajouter les poids obtenus comme nouvelle version dans `POIDS_FAMILLES`, puis comparer.
