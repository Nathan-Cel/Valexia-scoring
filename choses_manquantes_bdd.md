# Choses manquantes dans la BDD

Variables que l'extraction ne fournit pas et dont les ratios manquants ont besoin.
Référence : ENTREPRISE-A, exercice 2023 (N-1 disponible), **6 ratios sur 66 en `missing`**, tous faute de paramètres.

Rappel : une donnée absente n'est jamais remplacée par 0, le ratio sort en `status = "missing"`.
Sans la liasse N-1, 11 ratios de plus sortent en `missing` (croissance, variation du BFR, free cash flow...).

## Hors liasse (paramètres à fixer avec le porteur du projet)

| Paramètre | Contenu | Ratios bloqués |
|---|---|---|
| `PRIX` | Prix d'acquisition (mémorandum du cédant) | 5 : R09.1 Prix / EBE (**P1, demandé VALEXIA**), R09.2, R09.3, R09.4, R09.5 |
| `WACC` | Coût du capital | 2 : R03.4 ROCE − WACC, R09.5 VAN |
| `FCF_PREV` | Free cash flows prévisionnels | 1 : R09.5 VAN |

À passer via `calculer_tout(data, params={"PRIX": ..., "WACC": ..., "FCF_PREV": [...]})`.

## Remarques sur les données extraites

- ENTREPRISE-A a 0 sur la ligne achats de marchandises (FS), car tous ses achats sont en matières premières (FU).
  Le taux de marge commerciale (R02.1) sort donc à 100 % : c'est cohérent avec la liasse, pas un bug.
- ENTREPRISE-A 2025 (`docs/SARL ENTREPRISE-A/V2 -Exercice du 2024-10-01 au 2025-09-30.pdf`) : la ligne YP (effectif) est vide
  dans la liasse. R01.4 et R01.5 sortent en `not_significant` (effectif nul).
- `CB` (loyers de crédit-bail, 2053 renvois HP + HQ) n'est pas extrait : aucun ratio ne l'utilise pour l'instant.
