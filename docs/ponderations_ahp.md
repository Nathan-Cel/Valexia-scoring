# Pondération des familles et atelier AHP (SCRUM-96)

État au 02/12/2026. Paramètres du score : version **0.2.0** (`module_score/config.py`).

## 1. Les deux jeux de poids

Le mail de M. Akbi du 25/11/2026 propose de nouveaux poids. Ils sont maintenant **actifs**
(`PONDERATION_ACTIVE = "akbi-2026-11-25"`). Les anciens poids de l'équipe restent dans `config.PONDERATIONS`
sous le nom `equipe-0.1.0`, pour pouvoir comparer les deux.

| Famille | Équipe 0.1.0 | Akbi 25/11 (actif) | Écart |
|---|---:|---:|---:|
| Solvabilité & endettement | 20 | 20 | 0 |
| Cash & investissements | 15 | **20** | +5 |
| Rentabilité | 15 | **12** | −3 |
| Marges | 12 | **10** | −2 |
| Trésorerie | 10 | 10 | 0 |
| Liquidité | 10 | **8** | −2 |
| BFR | 10 | **8** | −2 |
| Croissance & activité | 5 | **8** | +3 |
| Point mort | 3 | **4** | +1 |
| **Total** | 100 | 100 | |

Les poids de M. Akbi donnent plus d'importance à la capacité à générer du cash et à la croissance, et moins aux
indicateurs comptables (rentabilité, marges) et au cycle d'exploitation (liquidité, BFR).

Rien d'autre ne change : bornes de notation, poids P1/P2/P3, plafonds et classes restent ceux de la version 0.1.0.

## 2. Test sur ENTREPRISE-A

Les deux jeux de poids, appliqués aux deux exercices ENTREPRISE-A
(`python scripts/comparer_ponderations.py`) :

| Exercice | Poids équipe 0.1.0 | Poids Akbi 25/11 | Écart |
|---|---|---|---:|
| 2022 | 77,9 (B, Favorable sous réserve du prix) | 78,9 (B, Favorable sous réserve du prix) | +1,0 |
| 2023 | 66,8 (B, Favorable sous réserve du prix) | **64,9 (C, À approfondir)** | −1,9 |

Les notes des familles ne changent pas avec les poids :

| Famille | Note 2022 | Note 2023 |
|---|---:|---:|
| Solvabilité & endettement | 91,0 | 84,2 |
| Rentabilité | 99,5 | 88,8 |
| Cash & investissements | 87,0 | **46,5** |
| Marges | 65,0 | 63,3 |
| Trésorerie | 76,5 | 70,7 |
| Liquidité | 55,4 | 65,7 |
| BFR | 51,3 | 42,9 |
| Croissance & activité | non notée (pas de N-1) | 40,6 |
| Point mort | 58,3 | 68,7 |

À retenir :

- **2023 passe de B à C.** Le cash (46,5) pèse maintenant 20 points au lieu de 15, et la rentabilité (88,8)
  n'en pèse plus que 12 au lieu de 15. Les nouveaux poids font donc ressortir la dégradation du cash entre 2022 et
  2023, que les anciens poids masquaient en partie derrière une bonne rentabilité. C'est l'effet recherché.
- **Le changement de classe tient à 0,1 point** : 64,9, pour un seuil de B à 65. La classe d'ENTREPRISE-A 2023 est
  donc sensible aux poids comme aux seuils des classes. Cela confirme qu'il faut une analyse de sensibilité
  (SCRUM-101) et d'autres liasses que ENTREPRISE-A avant de figer les paramètres.
- En 2022, la croissance n'est pas notée faute de N-1 : son poids se répartit sur les autres familles.

## 3. Atelier AHP

### Méthode

La méthode AHP de Saaty fixe les poids à partir de comparaisons par paires. Pour chaque paire de familles,
on répond à la question « laquelle compte le plus pour juger la santé financière d'une cible, et de combien ? »
sur l'échelle suivante :

| Valeur | Sens |
|---:|---|
| 1 | aussi importante |
| 3 | un peu plus importante |
| 5 | nettement plus importante |
| 7 | beaucoup plus importante |
| 9 | extrêmement plus importante |
| 2, 4, 6, 8 | valeurs intermédiaires |
| 1/3, 1/5… | c'est l'autre famille qui l'emporte |

Avec 9 familles, cela fait 36 comparaisons. Les poids sont le **vecteur propre principal** de la matrice.
Le **ratio de cohérence** CR = CI / RI, avec CI = (λmax − 9) / 8 et RI = 1,45 pour n = 9, mesure si les
réponses se contredisent (par exemple A > B, B > C, mais C > A). Au-delà de **CR = 0,10**, il faut revoir les
comparaisons.

Le calcul se trouve dans `module_score/ahp.py` (pur Python, testé dans `tests/test_ahp.py`).

### Matrice proposée

En attendant l'atelier, la matrice ci-dessous est **déduite des poids de M. Akbi**
(a_ij = w_i / w_j, arrondi à l'échelle de Saaty). Elle sert de point de départ : chaque case est un jugement
que M. Akbi confirme ou corrige. Il faut la lire en ligne : « Solvabilité est 5 fois plus importante que Point mort ».

| | Solva. | Renta. | Cash | Marges | Tréso. | Liquid. | BFR | Crois. | P. mort |
|---|---|---|---|---|---|---|---|---|---|
| **Solvabilité & endettement** | 1 | 2 | 1 | 2 | 2 | 3 | 3 | 3 | 5 |
| **Rentabilité** | 1/2 | 1 | 1/2 | 1 | 1 | 2 | 2 | 2 | 3 |
| **Cash & investissements** | 1 | 2 | 1 | 2 | 2 | 3 | 3 | 3 | 5 |
| **Marges** | 1/2 | 1 | 1/2 | 1 | 1 | 1 | 1 | 1 | 3 |
| **Trésorerie** | 1/2 | 1 | 1/2 | 1 | 1 | 1 | 1 | 1 | 3 |
| **Liquidité** | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| **BFR** | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| **Croissance & activité** | 1/3 | 1/2 | 1/3 | 1 | 1 | 1 | 1 | 1 | 2 |
| **Point mort** | 1/5 | 1/3 | 1/5 | 1/3 | 1/3 | 1/2 | 1/2 | 1/2 | 1 |

### Résultats

| Famille | Poids Akbi | Poids AHP | AHP arrondi |
|---|---:|---:|---:|
| Solvabilité & endettement | 20 | 21,1 | 21 |
| Cash & investissements | 20 | 21,1 | 21 |
| Rentabilité | 12 | 12,0 | 12 |
| Marges | 10 | 9,5 | 9 |
| Trésorerie | 10 | 9,5 | 9 |
| Liquidité | 8 | 7,7 | 8 |
| BFR | 8 | 7,7 | 8 |
| Croissance & activité | 8 | 7,7 | 8 |
| Point mort | 4 | 3,7 | 4 |

**λmax = 9,087 ; CI = 0,0108 ; CR = 0,0075**, très en dessous du seuil de 0,10 : la matrice est cohérente.

Les poids de M. Akbi peuvent donc s'exprimer en jugements de Saaty cohérents. Les écarts restent sous 1,1 point,
dus à l'arrondi sur l'échelle 1–9. Avec les poids AHP arrondis, ENTREPRISE-A donne 79,3 (B) en 2022 et 64,8 (C) en
2023, soit les mêmes classes qu'avec les poids de M. Akbi.

### Déroulé de l'atelier

1. Ouvrir `docs/atelier_ahp_modele.csv`, qui contient la matrice ci-dessus. Seul le triangle supérieur se
   remplit : le reste est déduit.
2. Pour chacune des 36 cases, M. Akbi confirme ou corrige la valeur proposée (`3`, `1/3`, `2`…).
3. Lancer `python -m module_score.ahp docs/atelier_ahp_modele.csv` : on obtient les poids, les poids arrondis
   à 100 et le CR.
4. Si CR ≥ 0,10, revoir en priorité les cases qui contredisent le plus le reste de la matrice, puis relancer.
5. Reporter les poids arrondis dans `config.PONDERATIONS` sous un nouveau nom (par exemple
   `ahp-atelier-2026-12-xx`), le rendre actif, passer `VERSION` à 0.3.0 et relancer
   `python scripts/comparer_ponderations.py` pour mesurer l'effet sur les liasses de test.

## 4. Reste à faire

- [ ] **Tenir l'atelier avec M. Akbi** : valider ou corriger la matrice, puis consigner ici la matrice finale,
  les poids et le CR.
- [ ] **Analyse de sensibilité** sur plusieurs liasses (SCRUM-101) : ENTREPRISE-A 2023 est à 0,1 point d'un
  changement de classe.
- [ ] Revoir aussi les poids P1/P2/P3 à l'intérieur des familles (3/2/1, jamais validés).
