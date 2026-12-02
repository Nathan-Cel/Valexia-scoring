"""Paramètres du VALEXIA score : bornes de notation, poids, plafonds et classes.

VERSION PROVISOIRE : les bornes, plafonds et classes sont des propositions de l'équipe. Les poids des familles sont
ceux proposés par M. Akbi le 25/11/2026 (SCRUM-96), à confirmer par l'atelier AHP (voir module_score/ahp.py et
docs/ponderations_ahp.md). Tout est regroupé ici pour être modifié sans toucher au calcul.

Historique des versions :
  0.1.0  premiers paramètres de l'équipe (poids 20/15/15/12/10/10/10/5/3)
  0.2.0  poids des familles proposés par M. Akbi (20/12/20/10/10/8/8/8/4) ; le reste est inchangé
"""
from __future__ import annotations

VERSION = "0.2.0"

# ---------------------------------------------------------------------------------------------------------------
# 1. Notation de chaque ratio sur 0-100
#    (x0, x100) : la note vaut 0 quand le ratio atteint x0, 100 quand il atteint x100, linéaire entre les deux.
#                 Pour un ratio « plus bas = mieux », x0 est simplement au-dessus de x100.
#    "signe"    : ratio en euros, noté 100 s'il est > 0, sinon 0 (sa valeur dépend de la taille de l'entreprise).
#    Un ratio absent de ce dictionnaire n'entre pas dans le score (ratio neutre, sectoriel ou redondant).
#    Les pourcentages sont des fractions : 0.10 = 10 %.
# ---------------------------------------------------------------------------------------------------------------
BORNES: dict[str, tuple[float, float] | str] = {
    # 1. Croissance & activité  (R01.4 / R01.5 : dépendent du secteur, hors score)
    "R01.1": (-0.10, 0.10),   # croissance du CA
    "R01.2": (-0.20, 0.20),   # croissance de l'EBE
    "R01.3": (-0.30, 0.30),   # croissance du résultat net
    # 2. Marges  (R02.1, R02.8, R02.9 : dépendent du secteur, hors score)
    "R02.2": (0.10, 0.50),    # marge brute globale
    "R02.3": (0.10, 0.45),    # taux de valeur ajoutée
    "R02.4": (0.00, 0.15),    # taux d'EBE
    "R02.5": (0.00, 0.10),    # marge d'exploitation
    "R02.6": (0.00, 0.08),    # marge nette
    "R02.7": (1.00, 0.60),    # charges de personnel / VA (plus bas = mieux)
    # 3. Rentabilité  (R03.5 : dépend du secteur, hors score)
    "R03.1": (0.00, 0.15),    # ROE
    "R03.2": (0.00, 0.12),    # rentabilité économique après impôt
    "R03.3": (0.00, 0.15),    # ROCE avant impôt
    "R03.4": (-0.05, 0.05),   # ROCE après impôt − WACC
    "R03.6": (0.08, 0.02),    # coût apparent de la dette
    "R03.7": (-0.05, 0.05),   # effet de levier
    "R03.8": (0.00, 0.08),    # ROA
    # 4. Point mort  (R04.1 / R04.5 en euros : redondants avec R04.2, hors score)
    "R04.2": (0.00, 0.25),    # marge de sécurité
    "R04.3": (10.0, 2.0),     # levier opérationnel
    "R04.4": (365, 250),      # point mort en jours
    "R04.6": (10.0, 2.0),     # élasticité globale
    # 5. Solvabilité & endettement
    "R05.1": (0.10, 0.40),    # autonomie financière
    "R05.2": (2.0, 0.0),      # gearing
    "R05.3": (1.5, 0.0),      # endettement net / CP
    "R05.4": (5.0, 0.0),      # dette nette / EBE
    "R05.5": (6.0, 1.0),      # dettes financières / CAF (années)
    "R05.6": (1.0, 8.0),      # couverture des intérêts
    "R05.7": (0.40, 0.05),    # frais financiers / EBE
    "R05.8": (0.85, 0.40),    # endettement global
    "R05.9": (0.5, 2.0),      # CP / capital social
    "R05.10": (-0.20, 0.10),  # variation des CP
    # 6. Liquidité
    "R06.1": "signe",         # fonds de roulement
    "R06.2": (0.8, 2.0),      # liquidité générale
    "R06.3": (0.5, 1.2),      # liquidité réduite
    "R06.4": (0.0, 0.5),      # liquidité immédiate
    # 7. BFR  (R07.1, R07.6, R07.7 : neutres, hors score)
    "R07.2": (120, 20),       # BFR en jours de CA
    "R07.3": (90, 30),        # délai clients
    "R07.4": (120, 45),       # délai fournisseurs
    "R07.5": (180, 30),       # rotation des stocks
    # 8. Cash & investissements  (R08.5, R08.8 : neutres, hors score)
    "R08.1": "signe",         # CAF
    "R08.2": (0.00, 0.08),    # CAF / CA
    "R08.3": "signe",         # free cash flow
    "R08.4": (0.00, 0.70),    # conversion de l'EBE en cash
    "R08.6": (0.3, 1.0),      # investissements / dotations
    "R08.7": (0.90, 0.50),    # vétusté des immobilisations
    # 10. Trésorerie  (R10.1 burn rate : redondant avec R10.2, hors score)
    "R10.2": (3, 18),         # runway en mois
    "R10.3": "signe",         # trésorerie nette
    "R10.4": (0, 60),         # trésorerie en jours de charges
    # 9. Valorisation : notée à part (note de prix), pas dans le score de santé
    "R09.1": (8.0, 4.0),      # prix / EBE
    "R09.2": (9.0, 5.0),      # valeur d'entreprise / EBE
    "R09.3": (15.0, 7.0),     # PER
    "R09.5": "signe",         # VAN du projet
}

# Ratio « non significatif » (dénominateur nul ou négatif) : note imposée quand la cause est connue.
# 0 = cause défavorable (ex. EBE négatif) ; 100 = cause favorable (ex. aucune charge d'intérêts).
# Un ratio non significatif absent de cette liste est simplement écarté.
NOTE_SI_NON_SIGNIFICATIF: dict[str, float] = {
    "R02.7": 0,    # valeur ajoutée ≤ 0
    "R03.1": 0,    # capitaux propres ≤ 0
    "R04.2": 0,    # taux de marge sur coûts variables ≤ 0
    "R04.4": 0,
    "R05.2": 0,    # capitaux propres ≤ 0
    "R05.3": 0,
    "R05.4": 0,    # EBE ≤ 0
    "R05.5": 0,    # CAF ≤ 0
    "R05.6": 100,  # aucune charge d'intérêts
    "R05.7": 0,    # EBE ≤ 0
    "R08.4": 0,    # EBE ≤ 0
    "R10.2": 100,  # aucune consommation de trésorerie
    "R09.1": 0,
    "R09.2": 0,
    "R09.3": 0,
}

# ---------------------------------------------------------------------------------------------------------------
# 2. Poids
# ---------------------------------------------------------------------------------------------------------------
POIDS_PRIORITE = {"P1": 3, "P2": 2, "P3": 1}

# numéro de famille (module_ratios) -> nom court. La famille 9 (valorisation) est hors score.
NOMS_FAMILLES: dict[int, str] = {
    5: "Solvabilité & endettement",
    3: "Rentabilité",
    8: "Cash & investissements",
    2: "Marges",
    10: "Trésorerie",
    6: "Liquidité",
    7: "BFR",
    1: "Croissance & activité",
    4: "Point mort",
}

# Jeux de poids des familles (sur 100), gardés côte à côte pour pouvoir les comparer (SCRUM-96).
PONDERATIONS: dict[str, dict[int, float]] = {
    # 0.1.0 : proposition initiale de l'équipe
    "equipe-0.1.0": {5: 20, 3: 15, 8: 15, 2: 12, 10: 10, 6: 10, 7: 10, 1: 5, 4: 3},
    # 0.2.0 : proposition de M. Akbi (mail du 25/11/2026) ; plus de poids sur le cash et la croissance,
    #         moins sur la rentabilité comptable, les marges, la liquidité et le BFR
    "akbi-2026-11-25": {5: 20, 3: 12, 8: 20, 2: 10, 10: 10, 6: 8, 7: 8, 1: 8, 4: 4},
}
PONDERATION_ACTIVE = "akbi-2026-11-25"


def familles(ponderation: str | dict[int, float] | None = None) -> dict[int, tuple[str, float]]:
    """{numéro: (nom, poids)} pour un jeu de poids nommé de PONDERATIONS, un dict {numéro: poids}, ou l'actif."""
    if ponderation is None:
        ponderation = PONDERATION_ACTIVE
    poids = PONDERATIONS[ponderation] if isinstance(ponderation, str) else ponderation
    if set(poids) != set(NOMS_FAMILLES):
        raise ValueError(f"il faut un poids pour chacune des familles {sorted(NOMS_FAMILLES)}")
    return {num: (NOMS_FAMILLES[num], poids[num]) for num in NOMS_FAMILLES}


FAMILLES: dict[int, tuple[str, float]] = familles()
FAMILLE_PRIX = 9

# ---------------------------------------------------------------------------------------------------------------
# 3. Règles éliminatoires : le score ne peut pas dépasser le plafond si la condition est vraie.
#    condition = liste de (ratio, opérateur, seuil), toutes vraies ; le plafond le plus bas s'applique.
# ---------------------------------------------------------------------------------------------------------------
PLAFONDS: list[dict] = [
    {"regle": "Capitaux propres négatifs", "conditions": [("R05.1", "<", 0)], "plafond": 20},
    {"regle": "Capitaux propres inférieurs à la moitié du capital social (alerte légale)",
     "conditions": [("R05.9", "<", 0.5)], "plafond": 30},
    {"regle": "EBE négatif", "conditions": [("R02.4", "<", 0)], "plafond": 40},
    {"regle": "Trésorerie nette négative et liquidité générale < 1",
     "conditions": [("R10.3", "<", 0), ("R06.2", "<", 1)], "plafond": 40},
    {"regle": "Dette nette supérieure à 6 années d'EBE", "conditions": [("R05.4", ">", 6)], "plafond": 50},
]

# ---------------------------------------------------------------------------------------------------------------
# 4. Lecture du score
# ---------------------------------------------------------------------------------------------------------------
# (score minimal, classe, appréciation), du meilleur au moins bon
CLASSES: list[tuple[float, str, str]] = [
    (80, "A", "Excellent"),
    (65, "B", "Bon"),
    (50, "C", "Moyen"),
    (35, "D", "Fragile"),
    (0, "E", "Critique"),
]

SEUIL_CONFIANCE = 0.60   # en dessous, le score est affiché comme « indicatif »
SEUIL_PRIX = 50          # note de prix sous laquelle le prix est jugé trop élevé
