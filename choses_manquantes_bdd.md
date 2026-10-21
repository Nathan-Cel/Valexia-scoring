# Choses manquantes dans la BDD

L'extraction (`module_extraction`) lit les formulaires **2050 à 2053** de chaque PDF. Chaque fichier est daté
(`exercice`, `date_cloture`, `duree_mois`) et les exercices d'une même entreprise sont rattachés par SIRET :
la liasse de l'année précédente fournit les données N-1.

Sur `testing_doc/` (ENTREPRISE-A, clôtures 2022-09-30 et 2023-09-30) :

| Exercice | N-1 disponible | Ratios calculés | `missing` |
|---|---|---|---|
| 2022 | non (liasse 2021 absente) | 37 / 66 | 29 |
| 2023 | oui (liasse 2022) | 43 / 66 | 23 |

Ce fichier liste les données à ajouter pour débloquer le reste.

Rappel : une donnée absente n'est jamais remplacée par 0, le ratio sort en `status = "missing"`.

## 1. Données de l'exercice précédent (N-1) – ✅ résolu si la liasse N-1 est dans le dossier

Lues sur la liasse de l'exercice précédent (même SIRET, clôture un an avant), voir `trouver_precedent`.
Vérifié sur ENTREPRISE-A 2023 : CA N-1 = 1 693 700 € et croissance du CA = −7,08 %, comme dans la plaquette du comptable.

| Donnée | Libellé | Source | Ratios débloqués |
|---|---|---|---|
| `CA_N1` | Chiffre d'affaires net N-1 | 2052 FL (liasse N-1) | R01.1 Croissance du CA (**P1, demandé VALEXIA**) |
| `EBE_N1` | EBE N-1 | recalculé sur la liasse N-1 | R01.2 Croissance de l'EBE |
| `RN_N1` | Résultat net N-1 | 2053 HN (liasse N-1) | R01.3 Croissance du résultat net |
| `CP_N1` | Capitaux propres N-1 | 2051 DL (liasse N-1) | R05.10 Variation des capitaux propres |
| `STOCKS_N1`, `CLIENTS_N1`, `FOURN_N1` | Stocks, clients, fournisseurs N-1 | 2050 / 2051 (liasse N-1) | R07.6 Variation du BFR, R07.7 Variation des dettes fournisseurs |

Reste à faire :
- **Le plus ancien exercice du dossier n'a jamais de N-1** (ici 2022). Il faut ajouter la liasse 2021, ou lire la
  colonne N-1 imprimée sur les liasses qui en ont une (absente sur les PDF ENTREPRISE-A).
- Le N-1 ne suffit pas pour R08.3 Free cash flow, R10.1 Burn rate et R10.2 Runway (il faut aussi `CAPEX`)
  ni pour R08.8 Taux de distribution (il faut aussi `DIV`).

## 2. Renvois et annexes de la liasse (non extraits aujourd'hui)

| Donnée | Libellé | Source liasse | Ratios bloqués |
|---|---|---|---|
| `TRANSFERTS` | dont transferts de charges | 2053 renvoi A1 | R08.1 CAF (**P1**), R08.2 CAF / CA, R05.5 Capacité de remboursement |
| `CBC` | dont concours bancaires courants | 2051 renvoi EH | R10.3 Trésorerie nette (**P1**) |
| `ACTIF_1AN` | Créances à moins d'un an | 2057 VU | R06.2 Liquidité générale (**P1**), R06.3 |
| `DETTES_1AN` | Dettes à moins d'un an | 2057 VZ | R06.1, R06.2 (**P1**), R06.3, R06.4 |
| `CAPEX` | Acquisitions d'immobilisations | 2054 ØG | R08.3 Free cash flow (**P1**), R08.5, R08.6, R10.1, R10.2 |
| `DIV` | Dividendes distribués | 2058-C ZE | R08.8 Taux de distribution |
| `EFF` | Effectif moyen | YP | R01.4 CA par salarié, R01.5 VA par salarié |
| `CB` | Loyers de crédit-bail | 2053 renvois HP + HQ | aucun ratio pour l'instant |

## 3. Paramètres d'analyse (hors liasse, à fixer avec le porteur du projet)

| Paramètre | Libellé | Ratios bloqués |
|---|---|---|
| `PRIX` | Prix d'acquisition (mémorandum du cédant) | R09.1 Prix / EBE (**P1, demandé VALEXIA**), R09.2, R09.3, R09.4, R09.5 |
| `WACC` | Coût du capital attendu | R03.4 ROCE − WACC, R09.5 VAN |
| `FCF_PREV` | Free cash flows prévisionnels (années 1..n) | R09.5 VAN du projet de reprise |

À passer via `calculer_tout(data, params={"PRIX": ..., "WACC": ..., "FCF_PREV": [...]})`.

## Priorités suggérées

1. **`CAPEX` (2054 ØG)** : avec le N-1 déjà en place, débloque le free cash flow (P1), le burn rate et le runway.
2. **Renvois 2053 A1 / 2051 EH et tableau 2057** : CAF, trésorerie nette et liquidité, tous P1.
3. **`PRIX`** : nécessaire pour R09.1, demandé explicitement dans la fiche VALEXIA.

Les formulaires 2054, 2057 et 2058 sont déjà présents dans les PDF ENTREPRISE-A : il suffit d'étendre l'extraction.

## Remarque sur les données extraites

ENTREPRISE-A a 0 sur la ligne achats de marchandises (FS), car tous ses achats sont en matières premières (FU).
Le taux de marge commerciale (R02.1) sort donc à 100 % : c'est cohérent avec la liasse, pas un bug.
