<!-- Fichier généré par documentation/generer.py : ne pas modifier à la main. -->

# Les 66 ratios

Notation : note 0 à la borne x0, 100 à la borne x100, linéaire entre les deux ; « signe » : 100 si positif, sinon 0 ; « hors score » : calculé et affiché, mais pas noté. Détail dans `score.md`.

| Id | Ratio | Formule | Unité | Sens | Priorité | Notation (x0 → x100) |
|---|---|---|---|---|---|---|
| **1. Croissance & activité** | | | | | | |
| R01.1 | Croissance du chiffre d'affaires | (CA − CA_N1) / CA_N1 | pct | up | P1 | -0.1 → 0.1 |
| R01.2 | Croissance de l'EBE | (EBE − EBE_N1) / \|EBE_N1\| | pct | up | P2 | -0.2 → 0.2 |
| R01.3 | Croissance du résultat net | (RN − RN_N1) / \|RN_N1\| | pct | up | P3 | -0.3 → 0.3 |
| R01.4 | Productivité apparente (CA par salarié) | CA / EFF | eur | up | P3 | hors score |
| R01.5 | Valeur ajoutée par salarié | VA / EFF | eur | up | P3 | hors score |
| **2. Marges & formation du résultat (SIG)** | | | | | | |
| R02.1 | Taux de marge commerciale | MARGE_COM / VM | pct | up | P2 | hors score |
| R02.2 | Taux de marge brute globale | (MARGE_COM + PROD − (ACH_MP + VAR_MP)) / CA | pct | up | P2 | 0.1 → 0.5 |
| R02.3 | Taux de valeur ajoutée | VA / CA | pct | up | P2 | 0.1 → 0.45 |
| R02.4 | Taux d'EBE (marge d'EBE) | EBE / CA | pct | up | P1 | 0 → 0.15 |
| R02.5 | Marge d'exploitation | RE / CA | pct | up | P1 | 0 → 0.1 |
| R02.6 | Marge nette | RN / CA | pct | up | P1 | 0 → 0.08 |
| R02.7 | Poids des charges de personnel dans la VA | (SAL + CHSOC) / VA | pct | down | P2 | 1 → 0.6 |
| R02.8 | Charges de personnel / CA | (SAL + CHSOC) / CA | pct | down | P3 | hors score |
| R02.9 | Charges externes / CA | ACE / CA | pct | down | P3 | hors score |
| **3. Rentabilité des capitaux** | | | | | | |
| R03.1 | Rentabilité des capitaux propres (ROE) | RN / CP | pct | up | P1 | 0 → 0.15 |
| R03.2 | Rentabilité économique après impôt (Ka) | NOPAT / ACTIF_ECO | pct | up | P2 | 0 → 0.12 |
| R03.3 | ROCE avant impôt | RE / CAP_EMPL | pct | up | P1 | 0 → 0.15 |
| R03.4 | ROCE après impôt − WACC (création de valeur) | NOPAT / CAP_EMPL − WACC | pct | up | P2 | -0.05 → 0.05 |
| R03.5 | Rotation de l'actif économique | CA / ACTIF_ECO | x | up | P3 | hors score |
| R03.6 | Coût apparent de la dette (Kd) | INT / DETTES_FIN | pct | down | P3 | 0.08 → 0.02 |
| R03.7 | Effet de levier financier | (Ka − INT × (1 − TAUX_IS) / DETTES_FIN) × DETTES_FIN / CP | pct | up | P3 | -0.05 → 0.05 |
| R03.8 | Rentabilité de l'actif (ROA) | RN / TOTAL_ACTIF | pct | up | P3 | 0 → 0.08 |
| **4. Risque d'exploitation (point mort)** | | | | | | |
| R04.1 | Seuil de rentabilité (point mort) | CH_FIXES / TAUX_MCV | eur | down | P2 | hors score |
| R04.2 | Marge de sécurité | (CA − R04.1) / CA | pct | up | P1 | 0 → 0.25 |
| R04.3 | Levier opérationnel (élasticité E) | CA / (CA − R04.1) | x | down | P2 | 10 → 2 |
| R04.4 | Point mort en jours | R04.1 / CA × JOURS | days | down | P3 | 365 → 250 |
| R04.5 | Seuil de rentabilité global (CA**) | (CH_FIXES + CFIN) / TAUX_MCV | eur | down | P3 | hors score |
| R04.6 | Élasticité globale E′ (levier financier) | CA / (CA − R04.5) | x | down | P3 | 10 → 2 |
| **5. Structure financière & endettement** | | | | | | |
| R05.1 | Ratio de solvabilité (autonomie) | CP / TOTAL_PASSIF | pct | up | P1 | 0.1 → 0.4 |
| R05.2 | Gearing (dettes financières / CP) | DETTES_FIN / CP | x | down | P1 | 2 → 0 |
| R05.3 | Endettement net / CP | DETTE_NETTE / CP | x | down | P2 | 1.5 → 0 |
| R05.4 | Dette nette / EBE | DETTE_NETTE / EBE | x | down | P1 | 5 → 0 |
| R05.5 | Capacité de remboursement | DETTES_FIN / CAF | x | down | P2 | 6 → 1 |
| R05.6 | Couverture des intérêts | RE / INT | x | up | P2 | 1 → 8 |
| R05.7 | Poids des frais financiers | CFIN / EBE | pct | down | P3 | 0.4 → 0.05 |
| R05.8 | Taux d'endettement global | TOTAL_DETTES / TOTAL_PASSIF | pct | down | P3 | 0.85 → 0.4 |
| R05.9 | Capitaux propres / capital social (alerte légale < 0,5) | CP / CAPITAL | x | up | P1 | 0.5 → 2 |
| R05.10 | Variation des capitaux propres | (CP − CP_N1) / \|CP_N1\| | pct | up | P3 | -0.2 → 0.1 |
| **6. Liquidité (approche patrimoniale)** | | | | | | |
| R06.1 | Fonds de roulement patrimonial | ACTIF_CIRC − DETTES_1AN | eur | up | P2 | signe |
| R06.2 | Liquidité générale | (STOCKS + ACTIF_1AN + TRESO) / DETTES_1AN | x | up | P1 | 0.8 → 2 |
| R06.3 | Liquidité réduite | (ACTIF_1AN + TRESO) / DETTES_1AN | x | up | P2 | 0.5 → 1.2 |
| R06.4 | Liquidité immédiate | TRESO / DETTES_1AN | x | up | P2 | 0 → 0.5 |
| **7. Cycle d'exploitation & BFR** | | | | | | |
| R07.1 | BFR d'exploitation | STOCKS + CLIENTS − FOURN | eur | neutral | P1 | hors score |
| R07.2 | BFR d'exploitation en jours de CA | BFR_EXP / CA × JOURS | days | down | P1 | 120 → 20 |
| R07.3 | Délai clients (DSO) | CLIENTS / (CA × COEF_TVA) × JOURS | days | down | P1 | 90 → 30 |
| R07.4 | Délai fournisseurs (DPO) | FOURN / ((ACH_M + ACH_MP + ACE) × COEF_TVA) × JOURS | days | down | P2 | 120 → 45 |
| R07.5 | Rotation des stocks (jours) | STOCKS / CONSO × JOURS | days | down | P2 | 180 → 30 |
| R07.6 | Variation du BFR d'exploitation | BFR_EXP − BFR_EXP_N1 | eur | neutral | P2 | hors score |
| R07.7 | Variation des dettes fournisseurs | (FOURN − FOURN_N1) / FOURN_N1 | pct | neutral | P3 | hors score |
| **8. Flux de trésorerie & autofinancement** | | | | | | |
| R08.1 | Capacité d'autofinancement (CAF) | CAF (méthode soustractive PCG) | eur | up | P1 | signe |
| R08.2 | CAF / CA | CAF / CA | pct | up | P2 | 0 → 0.08 |
| R08.3 | Free cash flow | NOPAT + DOT_AM − DELTA_BFR − CAPEX | eur | up | P1 | signe |
| R08.4 | Conversion de l'EBE en cash | (EBE − DELTA_BFR − CAPEX) / EBE | pct | up | P3 | 0 → 0.7 |
| R08.5 | Taux d'investissement | CAPEX / CA | pct | neutral | P3 | hors score |
| R08.6 | Investissements / dotations | CAPEX / DOT_AM | x | up | P3 | 0.3 → 1 |
| R08.7 | Taux de vétusté des immobilisations | AMORT_CORP / IMMO_CORP | pct | down | P2 | 0.9 → 0.5 |
| R08.8 | Taux de distribution | DIV / RN_N1 | pct | neutral | P3 | hors score |
| **9. Valorisation & décision d'acquisition** | | | | | | |
| R09.1 | Prix / EBE | PRIX / EBE | x | down | P1 | 8 → 4 |
| R09.2 | Valeur d'entreprise / EBE | (PRIX + DETTE_NETTE) / EBE | x | down | P2 | 9 → 5 |
| R09.3 | Prix / résultat net (PER) | PRIX / RN | x | down | P3 | 15 → 7 |
| R09.4 | Prix / capitaux propres | PRIX / CP | x | neutral | P3 | hors score |
| R09.5 | VAN du projet de reprise | Σ FCF_PREV_t / (1 + WACC)^t − PRIX | eur | up | P2 | signe |
| **10. Indicateurs startup & trésorerie** | | | | | | |
| R10.1 | Burn rate mensuel | max(0, −FCF) / 12 | eur | down | P2 | hors score |
| R10.2 | Runway (autonomie de trésorerie) | TRESO / burn rate mensuel | months | up | P2 | 3 → 18 |
| R10.3 | Trésorerie nette | TRESO − CBC | eur | up | P1 | signe |
| R10.4 | Trésorerie en jours de charges | TRESO / CHARGES_DECAISS × JOURS | days | up | P3 | 0 → 60 |
