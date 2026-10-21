# Choses manquantes dans la BDD

L'extraction (`module_extraction`) ne lit que les formulaires **2050 à 2053** d'un seul exercice.
Sur le PDF de test (ENTREPRISE-A, clôture 2024-09-30), **37 ratios sur 66 sont calculés, 29 sont `missing`**.
Ce fichier liste les données à ajouter pour les débloquer.

Rappel : une donnée absente n'est jamais remplacée par 0, le ratio sort en `status = "missing"`.

## 1. Données de l'exercice précédent (N-1)

À récupérer en extrayant **la liasse N-1** (ou la colonne N-1 des formulaires 2050 / 2052).

| Donnée | Libellé | Source liasse | Ratios bloqués |
|---|---|---|---|
| `CA_N1` | Chiffre d'affaires net N-1 | 2052 FL (N-1) | R01.1 Croissance du CA (**P1, demandé VALEXIA**) |
| `EBE_N1` | EBE N-1 | calculé sur la liasse N-1 | R01.2 Croissance de l'EBE |
| `RN_N1` | Résultat net N-1 | 2053 HN (N-1) | R01.3 Croissance du résultat net, R08.8 Taux de distribution |
| `CP_N1` | Capitaux propres N-1 | 2051 DL (N-1) | R05.10 Variation des capitaux propres |
| `STOCKS_N1` | Stocks nets N-1 | 2050 colonne N-1 | R07.6, R08.3, R10.1, R10.2 |
| `CLIENTS_N1` | Clients nets N-1 | 2050 colonne N-1 | R07.6, R08.3, R10.1, R10.2 |
| `FOURN_N1` | Dettes fournisseurs N-1 | 2051 DX (N-1) | R07.6, R07.7, R08.3, R10.1, R10.2 |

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

1. **Liasse N-1** : une seule extraction en plus débloque la croissance (R01.x), la variation du BFR et le free cash flow (avec `CAPEX`).
2. **Renvois 2053 A1 / 2051 EH et tableau 2057** : CAF, trésorerie nette et liquidité, tous P1.
3. **`PRIX`** : nécessaire pour R09.1, demandé explicitement dans la fiche VALEXIA.

## Remarque sur les données extraites

ENTREPRISE-A a 0 sur la ligne achats de marchandises (FS), car tous ses achats sont en matières premières (FU).
Le taux de marge commerciale (R02.1) sort donc à 100 % : c'est cohérent avec la liasse, pas un bug.
