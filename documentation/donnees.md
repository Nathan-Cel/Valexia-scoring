<!-- Fichier généré par documentation/generer.py : ne pas modifier à la main. -->

# Dictionnaire des données

## Données lues dans la liasse

| Clé | Libellé | Liasse (formulaire, code) | Définition |
|---|---|---|---|
| `CA` | Chiffre d'affaires net | 2052 FL | Total des ventes de l'exercice (marchandises, biens produits et services), hors taxes. C'est la taille de l'activité. |
| `CA_N1` | Chiffre d'affaires net N-1 | 2052 FL (liasse N-1) | Chiffre d'affaires de l'exercice précédent, lu sur la liasse N-1. Sert à mesurer la croissance. |
| `VM` | Ventes de marchandises | 2052 FC | Ventes de marchandises : produits revendus en l'état, sans transformation (activité de négoce). |
| `ACH_M` | Achats de marchandises | 2052 FS | Achats de marchandises destinées à être revendues en l'état. |
| `VAR_M` | Variation de stock de marchandises | 2052 FT | Variation du stock de marchandises (stock initial − stock final). Positive si le stock a baissé : on a vendu plus que ce qu'on a acheté. |
| `PROD_STK` | Production stockée | 2052 FM | Production stockée : variation des stocks de produits fabriqués par l'entreprise mais pas encore vendus. |
| `PROD_IMM` | Production immobilisée | 2052 FN | Production immobilisée : travaux faits par l'entreprise pour elle-même (machine construite en interne, logiciel développé...). |
| `SUBV` | Subventions d'exploitation | 2052 FO | Subventions d'exploitation reçues (aides publiques liées à l'activité courante). |
| `REPRISES` | Reprises sur amortissements et provisions, transferts de charges | 2052 FP | Reprises sur amortissements et provisions d'exploitation, et transferts de charges : produits sans encaissement, qui annulent des charges passées. |
| `TRANSFERTS` | dont transferts de charges | 2053 renvoi A1 | Transferts de charges : charges refacturées ou reclassées (indemnités d'assurance, remboursements de formation...). Inclus dans les reprises mais ce ne sont pas de vraies reprises. |
| `AUTRES_PR` | Autres produits d'exploitation | 2052 FQ | Autres produits d'exploitation (redevances, produits divers de gestion courante). |
| `ACH_MP` | Achats de matières premières et approvisionnements | 2052 FU | Achats de matières premières et autres approvisionnements utilisés pour produire. |
| `VAR_MP` | Variation de stock de matières premières | 2052 FV | Variation du stock de matières premières (stock initial − stock final). |
| `ACE` | Autres achats et charges externes | 2052 FW | Autres achats et charges externes : loyers, sous-traitance, énergie, honoraires, transport, publicité, intérim... |
| `IMPOTS` | Impôts, taxes et versements assimilés | 2052 FX | Impôts, taxes et versements assimilés liés à l'activité (CFE, taxe foncière, taxe d'apprentissage...), hors impôt sur les bénéfices. |
| `SAL` | Salaires et traitements | 2052 FY | Salaires et traitements bruts versés au personnel. |
| `CHSOC` | Charges sociales | 2052 FZ | Charges sociales patronales (cotisations URSSAF, retraite, prévoyance...). |
| `DOT_AM` | Dotations aux amortissements | 2052 GA | Dotations aux amortissements : constatation de l'usure des immobilisations. Charge sans décaissement. |
| `DOT_PR` | Dotations aux provisions d'exploitation | 2052 GB + GC + GD | Dotations aux provisions d'exploitation (créances douteuses, stocks dépréciés, risques). Charge sans décaissement. |
| `AUTRES_CH` | Autres charges d'exploitation | 2052 GE | Autres charges d'exploitation (pertes sur créances irrécouvrables, redevances...). |
| `RE` | Résultat d'exploitation | 2052 GG | Résultat d'exploitation : ce que rapporte le métier de l'entreprise, après amortissements et provisions mais avant frais financiers, éléments exceptionnels et impôt. |
| `PFIN` | Total des produits financiers | 2052 GP | Total des produits financiers (intérêts reçus, dividendes de filiales, gains de change...). |
| `REP_FIN` | Reprises sur provisions financières | 2052 GM | Reprises sur provisions financières. |
| `INT` | Intérêts et charges assimilées | 2052 GR | Intérêts et charges assimilées : le coût des emprunts et découverts. |
| `DOT_FIN` | Dotations financières aux amortissements et provisions | 2052 GQ | Dotations financières aux amortissements et provisions (dépréciation de titres...). |
| `CFIN` | Total des charges financières | 2052 GU | Total des charges financières (intérêts, pertes de change, dotations financières...). |
| `RCAI` | Résultat courant avant impôts | 2052 GW | Résultat courant avant impôts : résultat d'exploitation + résultat financier. Mesure la performance récurrente. |
| `PEXC_CAP` | Produits exceptionnels sur opérations en capital (dont cessions) | 2053 HB | Produits exceptionnels sur opérations en capital, principalement le prix de vente des immobilisations cédées. |
| `REP_EXC` | Reprises sur provisions exceptionnelles | 2053 HC | Reprises sur provisions exceptionnelles. |
| `CEXC_CAP` | Charges exceptionnelles sur opérations en capital (dont VNC cédées) | 2053 HF | Charges exceptionnelles sur opérations en capital, principalement la valeur comptable des immobilisations cédées. |
| `DOT_EXC` | Dotations exceptionnelles aux amortissements et provisions | 2053 HG | Dotations exceptionnelles aux amortissements et provisions (amortissements dérogatoires...). |
| `IS` | Impôts sur les bénéfices | 2053 HK | Impôt sur les bénéfices dû au titre de l'exercice. |
| `RN` | Résultat net | 2053 HN | Résultat net : bénéfice (ou perte) final de l'exercice, après toutes les charges et l'impôt. |
| `RN_N1` | Résultat net N-1 | 2058-C ØD ou 2053 HN (liasse N-1) | Résultat net de l'exercice précédent, lu sur la liasse N-1. |
| `EBE_N1` | EBE N-1 | Calculé sur la liasse N-1 ou SIG de la plaquette | Excédent brut d'exploitation de l'exercice précédent, recalculé sur la liasse N-1. |
| `CB` | Loyers de crédit-bail (mobilier + immobilier) | 2053 renvois HP + HQ | Loyers de crédit-bail (location avec option d'achat) : une forme de financement qui n'apparaît pas en dette au bilan. |
| `DIV` | Dividendes distribués | 2058-C ZE | Dividendes versés aux associés pendant l'exercice (prélevés sur le résultat de l'année précédente). |
| `EFF` | Effectif moyen | 2059-E YP | Effectif moyen salarié de l'exercice (nombre de personnes). |
| `IMMO_BRUT` | Immobilisations brutes | 2050 BJ | Immobilisations brutes : valeur d'achat de tout ce que l'entreprise possède durablement (machines, locaux, brevets, titres...). |
| `AMORT` | Amortissements et dépréciations des immobilisations | 2050 BK | Cumul des amortissements et dépréciations des immobilisations : la part déjà « consommée » de leur valeur. |
| `IMMO_CORP` | Immobilisations corporelles brutes | 2050 AN + AP + AR + AT + AV + AX | Immobilisations corporelles brutes : biens physiques durables (terrains, bâtiments, machines, véhicules, mobilier). |
| `AMORT_CORP` | Amortissements des immobilisations corporelles | 2050 AO + AQ + AS + AU + AW + AY | Cumul des amortissements des immobilisations corporelles. |
| `STOCKS` | Stocks et en-cours nets | 2050 BL à BU, colonne Net | Stocks et en-cours nets : marchandises, matières et produits détenus à la clôture, après dépréciation. |
| `STOCKS_N1` | Stocks et en-cours nets N-1 | 2050 colonne N-1 | Stocks nets à la clôture de l'exercice précédent. |
| `CLIENTS` | Clients et comptes rattachés nets | 2050 BX − BY | Créances clients nettes : ventes facturées mais pas encore encaissées à la clôture. |
| `CLIENTS_N1` | Clients nets N-1 | 2050 colonne N-1 | Créances clients nettes à la clôture de l'exercice précédent. |
| `AUTRES_CR` | Autres créances nettes | 2050 BZ − CA | Autres créances nettes (TVA à récupérer, avances au personnel, comptes courants...). |
| `VMP` | Valeurs mobilières de placement nettes | 2050 CD − CE | Valeurs mobilières de placement : placements financiers à court terme, facilement mobilisables. |
| `DISPO` | Disponibilités | 2050 CF | Disponibilités : argent en banque et en caisse à la date de clôture. |
| `ACTIF_CIRC` | Total actif circulant net | 2050 CJ − CK | Actif circulant net : stocks, créances, placements et disponibilités, c'est-à-dire ce qui tourne avec l'activité. |
| `TOTAL_ACTIF` | Total actif net | 2050 CO − 1A | Total du bilan, côté actif (valeurs nettes). Égal au total du passif. |
| `CAPITAL` | Capital social | 2051 DA | Capital social : apports des associés inscrits dans les statuts. |
| `CP` | Capitaux propres | 2051 DL | Capitaux propres : ce qui appartient aux associés (capital, réserves, résultats non distribués). Le coussin de sécurité de l'entreprise. |
| `CP_N1` | Capitaux propres N-1 | 2051 DL (liasse N-1) | Capitaux propres à la clôture de l'exercice précédent. |
| `AUTRES_FP` | Autres fonds propres | 2051 DO | Autres fonds propres (avances conditionnées, titres participatifs) : quasi-fonds propres. |
| `PROV_RC` | Provisions pour risques et charges | 2051 DR | Provisions pour risques et charges : sommes mises de côté pour des pertes probables (litiges, garanties...). |
| `EMPR_OBLIG` | Emprunts obligataires | 2051 DS + DT | Emprunts obligataires (convertibles ou non) : dettes levées auprès d'investisseurs. |
| `EMPR_ETAB` | Emprunts et dettes auprès des établissements de crédit | 2051 DU | Emprunts et dettes auprès des banques, y compris les découverts. |
| `CBC` | dont concours bancaires courants | 2051 renvoi EH | Concours bancaires courants : découverts et crédits de trésorerie à court terme, inclus dans les dettes bancaires. |
| `EMPR_DIV` | Emprunts et dettes financières divers (dont comptes courants d'associés) | 2051 DV | Emprunts et dettes financières divers, dont les comptes courants d'associés (argent prêté par les associés). |
| `AVANCES` | Avances et acomptes reçus | 2051 DW | Avances et acomptes reçus des clients sur des commandes pas encore livrées. |
| `FOURN` | Dettes fournisseurs | 2051 DX | Dettes fournisseurs : achats reçus mais pas encore payés à la clôture. |
| `FOURN_N1` | Dettes fournisseurs N-1 | 2051 DX (liasse N-1) | Dettes fournisseurs à la clôture de l'exercice précédent. |
| `FISC_SOC` | Dettes fiscales et sociales | 2051 DY | Dettes fiscales et sociales : salaires, cotisations, TVA et impôts restant à payer. |
| `DETTES_IMMO` | Dettes sur immobilisations | 2051 DZ | Dettes sur immobilisations : investissements reçus mais pas encore payés. |
| `AUTRES_DETTES` | Autres dettes | 2051 EA | Autres dettes (associés, dividendes à payer, divers). |
| `PCA` | Produits constatés d'avance | 2051 EB | Produits constatés d'avance : ventes facturées qui concernent l'exercice suivant. |
| `TOTAL_DETTES` | Total des dettes | 2051 EC | Total des dettes (financières, fournisseurs, fiscales et sociales, autres). |
| `TOTAL_PASSIF` | Total passif | 2051 EE | Total du bilan, côté passif. Égal au total de l'actif. |
| `ACTIF_1AN` | Créances à moins d'un an | 2057 VU | Créances à moins d'un an (annexe 2057) : ce qui sera encaissé dans l'année. |
| `DETTES_1AN` | Dettes à moins d'un an | 2057 VZ | Dettes à moins d'un an (annexe 2057) : ce qui devra être payé dans l'année. |
| `CAPEX` | Acquisitions d'immobilisations de l'exercice | 2054 ØJ | Investissements de l'exercice : acquisitions et créations d'immobilisations (annexe 2054). |

Une clé suffixée `_N1` est la même donnée lue dans la liasse de l'exercice précédent.

## Agrégats calculés

| Clé | Libellé | Formule |
|---|---|---|
| `MARGE_COM` | Marge commerciale | VM − (ACH_M + VAR_M) |
| `PROD` | Production de l'exercice | (CA − VM) + PROD_STK + PROD_IMM |
| `VA` | Valeur ajoutée | MARGE_COM + PROD − (ACH_MP + VAR_MP + ACE) |
| `EBE` | Excédent brut d'exploitation | VA + SUBV − IMPOTS − SAL − CHSOC |
| `CAF` | Capacité d'autofinancement (méthode soustractive PCG) | RN + (DOT_AM + DOT_PR + DOT_FIN + DOT_EXC) − (REPRISES − TRANSFERTS + REP_FIN + REP_EXC) − (PEXC_CAP − CEXC_CAP) |
| `NOPAT` | Résultat d'exploitation après impôt normatif | RE × (1 − TAUX_IS) si RE > 0, sinon RE |
| `DETTES_FIN` | Dettes financières | EMPR_OBLIG + EMPR_ETAB + EMPR_DIV |
| `TRESO` | Trésorerie disponible | DISPO + VMP |
| `DETTE_NETTE` | Dette financière nette | DETTES_FIN − TRESO |
| `BFR_EXP` | BFR d'exploitation | STOCKS + CLIENTS − FOURN |
| `BFR_EXP_N1` | BFR d'exploitation N-1 | STOCKS_N1 + CLIENTS_N1 − FOURN_N1 |
| `DELTA_BFR` | Variation du BFR d'exploitation | BFR_EXP − BFR_EXP_N1 |
| `CAP_EMPL` | Capital employé | (IMMO_BRUT − AMORT) + BFR_EXP |
| `ACTIF_ECO` | Actif économique (financement) | CP + DETTES_FIN |
| `CONSO` | Coût des achats consommés | ACH_M + VAR_M + ACH_MP + VAR_MP |
| `CH_VAR` | Charges variables (hypothèse cours FR) | CONSO + (1 − PART_FIXE_ACE) × ACE |
| `CH_FIXES` | Charges fixes (hypothèse cours FR) | PART_FIXE_ACE × ACE + IMPOTS + SAL + CHSOC + DOT_AM |
| `TAUX_MCV` | Taux de marge sur coûts variables | (CA − CH_VAR) / CA |
| `FCF` | Free cash flow | NOPAT + DOT_AM − DELTA_BFR − CAPEX |
| `CHARGES_DECAISS` | Charges d'exploitation décaissables | CONSO + ACE + IMPOTS + SAL + CHSOC |

## Paramètres

| Clé | Libellé | Valeur par défaut |
|---|---|---|
| `TAUX_IS` | Taux d'impôt sur les sociétés | 0.25 |
| `COEF_TVA` | Coefficient de TVA | 1.2 |
| `PART_FIXE_ACE` | Part fixe des charges externes | 0.5 |
| `JOURS` | Nombre de jours | 365 |
| `WACC` | Coût du capital (WACC) |  |
| `PRIX` | Prix d'acquisition |  |
| `FCF_PREV` | Free cash flows prévisionnels |  |
