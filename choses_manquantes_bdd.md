# Choses manquantes dans la BDD

**Toute la liasse est exploitée : il ne nous reste que 3 paramètres manquants**, qui bloquent les 6 derniers ratios.
Référence : ENTREPRISE-A, exercice 2023 (N-1 disponible), **60 ratios sur 66 calculés**.

Rappel : une donnée absente n'est jamais remplacée par 0, le ratio sort en `status = "missing"`.
Sans la liasse N-1, 11 ratios de plus sortent en `missing` (croissance, variation du BFR, free cash flow...) : c'est
normal pour le premier exercice d'un dossier.

## Les 3 paramètres restants (hors liasse, à fixer avec le porteur du projet)

Ils ne viennent pas des comptes de l'entreprise mais de l'offre de reprise et des hypothèses de l'acheteur.

| Paramètre | Contenu | Où le trouver | Ratios bloqués |
|---|---|---|---|
| `PRIX` | Prix d'acquisition | Mémorandum de cession du cédant | 5 : R09.1, R09.2, R09.3, R09.4, R09.5 |
| `WACC` | Coût moyen du financement de l'acheteur | Hypothèse (souvent 8–12 % pour une PME) | 2 : R03.4, R09.5 |
| `FCF_PREV` | Free cash flows prévisionnels (années 1..n) | Business plan de l'acheteur | 1 : R09.5 |

À passer via `calculer_tout(data, params={"PRIX": ..., "WACC": ..., "FCF_PREV": [...]})`.

## Les 6 ratios concernés

| Ratio | Formule | Priorité | Ce qu'il mesure | Repère |
|---|---|---|---|---|
| R09.1 Prix / EBE | PRIX / EBE | **P1, demandé VALEXIA** | Nombre d'années d'EBE pour payer le prix | PME : souvent 4× à 7× |
| R09.2 Valeur d'entreprise / EBE | (PRIX + DETTE_NETTE) / EBE | P2 | Idem, dettes reprises incluses | – |
| R09.3 Prix / résultat net (PER) | PRIX / RN | P3 | Nombre d'années de bénéfice pour payer le prix | – |
| R09.4 Prix / capitaux propres | PRIX / CP | P3 | Prime payée sur la valeur comptable | – |
| R09.5 VAN du projet de reprise | Σ FCF_PREV_t / (1 + WACC)^t − PRIX | P2 | Le rachat crée-t-il de la valeur ? | ≥ 0 |
| R03.4 ROCE après impôt − WACC | NOPAT / CAP_EMPL − WACC | P2 | Rentabilité du capital supérieure à son coût ? | > 0 |

## Remarques sur les données extraites

- ENTREPRISE-A a 0 sur la ligne achats de marchandises (FS), car tous ses achats sont en matières premières (FU).
  Le taux de marge commerciale (R02.1) sort donc à 100 % : c'est cohérent avec la liasse, pas un bug.
- ENTREPRISE-A 2025 (`docs/SARL ENTREPRISE-A/V2 -Exercice du 2024-10-01 au 2025-09-30.pdf`) : la ligne YP (effectif) est vide
  dans la liasse. R01.4 et R01.5 sortent en `not_significant` (effectif nul).
- `CB` (loyers de crédit-bail, 2053 renvois HP + HQ) n'est pas extrait : aucun ratio ne l'utilise pour l'instant.
