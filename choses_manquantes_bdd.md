# Choses manquantes dans la BDD

Variables que l'extraction ne fournit pas encore et dont les ratios manquants ont besoin.
Référence : ENTREPRISE-A, exercice 2023 (N-1 disponible), **23 ratios sur 66 en `missing`**.

Rappel : une donnée absente n'est jamais remplacée par 0, le ratio sort en `status = "missing"`.
Un ratio peut dépendre de plusieurs variables, d'où un total supérieur à 23.

## À extraire de la liasse (formulaires déjà présents dans les PDF)

| Variable | Contenu | Source liasse | Ratios bloqués |
|---|---|---|---|
| `CAPEX` | Acquisitions d'immobilisations de l'exercice | 2054 ØG | 6 : R08.3 Free cash flow (**P1**), R08.4 Conversion de l'EBE en cash, R08.5 Taux d'investissement, R08.6 Investissements / dotations, R10.1 Burn rate, R10.2 Runway |
| `DETTES_1AN` | Dettes à moins d'un an | 2057 VZ | 4 : R06.1 Fonds de roulement patrimonial, R06.2 Liquidité générale (**P1**), R06.3 Liquidité réduite, R06.4 Liquidité immédiate |
| `ACTIF_1AN` | Créances à moins d'un an | 2057 VU | 2 : R06.2, R06.3 |
| `TRANSFERTS` | dont transferts de charges | 2053 renvoi A1 | 3 : R08.1 CAF (**P1**), R08.2 CAF / CA, R05.5 Capacité de remboursement |
| `CBC` | dont concours bancaires courants | 2051 renvoi EH | 1 : R10.3 Trésorerie nette (**P1**) |
| `EFF` | Effectif moyen | YP | 2 : R01.4 CA par salarié, R01.5 VA par salarié |
| `DIV` | Dividendes distribués | 2058-C ZE | 1 : R08.8 Taux de distribution |

## Hors liasse (paramètres à fixer avec le porteur du projet)

| Paramètre | Contenu | Ratios bloqués |
|---|---|---|
| `PRIX` | Prix d'acquisition (mémorandum du cédant) | 5 : R09.1 Prix / EBE (**P1, demandé VALEXIA**), R09.2, R09.3, R09.4, R09.5 |
| `WACC` | Coût du capital | 2 : R03.4 ROCE − WACC, R09.5 VAN |
| `FCF_PREV` | Free cash flows prévisionnels | 1 : R09.5 VAN |

À passer via `calculer_tout(data, params={"PRIX": ..., "WACC": ..., "FCF_PREV": [...]})`.

## Priorités suggérées

1. **`CAPEX` (2054) et tableau 2057** : 10 ratios débloqués, dont 2 P1.
2. **Renvois 2053 A1 et 2051 EH** : CAF et trésorerie nette, tous deux P1.
3. **`PRIX`** : nécessaire pour R09.1, demandé explicitement dans la fiche VALEXIA.

## Remarque sur les données extraites

ENTREPRISE-A a 0 sur la ligne achats de marchandises (FS), car tous ses achats sont en matières premières (FU).
Le taux de marge commerciale (R02.1) sort donc à 100 % : c'est cohérent avec la liasse, pas un bug.
