"""Les 66 ratios du catalogue SCRUM-54 (Catalogue_ratios_sante_financiere.xlsx), mêmes identifiants.

Chaque ratio est une fonction pure du contexte : mêmes données -> même résultat.
`requested=True` marque les ratios explicitement demandés dans la fiche VALEXIA (SCRUM-55).
"""
from __future__ import annotations

from .model import Unit
from .registry import NotSignificant, div, positive, ratio

P1, P2, P3 = "P1", "P2", "P3"
UP, DOWN, NEUTRAL = "up", "down", "neutral"

COURS_FR = "Cours FR « Compréhension de l'information comptable et financière »"
PGE3 = "Cost Analysis & Budgeting (PGE3)"
FICHE = "Fiche projet VALEXIA"
TD_PGE2 = "TD PGE2 Guilbert Express"
STD = "Analyse financière standard (hors cours)"

# ---------------------------------------------------------------- 1. Croissance & activité
F1 = "1. Croissance & activité"


@ratio("R01.1", "Croissance du chiffre d'affaires", family=F1, formula="(CA − CA_N1) / CA_N1", unit=Unit.PCT,
       sense=UP, priority=P1, source=f"{FICHE} ; {PGE3}", benchmark="> 0 %", requested=True)
def r01_1(d):
    return div(d["CA"] - d["CA_N1"], d["CA_N1"], "CA N-1")


@ratio("R01.2", "Croissance de l'EBE", family=F1, formula="(EBE − EBE_N1) / |EBE_N1|", unit=Unit.PCT,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {FICHE}", benchmark="≥ croissance du CA")
def r01_2(d):
    return div(d["EBE"] - d["EBE_N1"], abs(d["EBE_N1"]), "EBE N-1")


@ratio("R01.3", "Croissance du résultat net", family=F1, formula="(RN − RN_N1) / |RN_N1|", unit=Unit.PCT,
       sense=UP, priority=P3, source=COURS_FR, benchmark="> 0 %")
def r01_3(d):
    return div(d["RN"] - d["RN_N1"], abs(d["RN_N1"]), "résultat net N-1")


@ratio("R01.4", "Productivité apparente (CA par salarié)", family=F1, formula="CA / EFF", unit=Unit.EUR,
       sense=UP, priority=P3, source=STD, benchmark="Benchmark sectoriel")
def r01_4(d):
    return div(d["CA"], d["EFF"], "effectif")


@ratio("R01.5", "Valeur ajoutée par salarié", family=F1, formula="VA / EFF", unit=Unit.EUR,
       sense=UP, priority=P3, source=f"{COURS_FR} ; {STD}", benchmark="Benchmark sectoriel")
def r01_5(d):
    return div(d["VA"], d["EFF"], "effectif")


# ---------------------------------------------------------------- 2. Marges & SIG
F2 = "2. Marges & formation du résultat (SIG)"


@ratio("R02.1", "Taux de marge commerciale", family=F2, formula="MARGE_COM / VM", unit=Unit.PCT,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {TD_PGE2}")
def r02_1(d):
    return div(d["MARGE_COM"], d["VM"], "ventes de marchandises")


@ratio("R02.2", "Taux de marge brute globale", family=F2, formula="(MARGE_COM + PROD − (ACH_MP + VAR_MP)) / CA",
       unit=Unit.PCT, sense=UP, priority=P2, source=COURS_FR)
def r02_2(d):
    return div(d["MARGE_COM"] + d["PROD"] - (d["ACH_MP"] + d["VAR_MP"]), d["CA"], "CA")


@ratio("R02.3", "Taux de valeur ajoutée", family=F2, formula="VA / CA", unit=Unit.PCT,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {TD_PGE2}")
def r02_3(d):
    return div(d["VA"], d["CA"], "CA")


@ratio("R02.4", "Taux d'EBE (marge d'EBE)", family=F2, formula="EBE / CA", unit=Unit.PCT,
       sense=UP, priority=P1, source=f"{COURS_FR} ; {PGE3} ; {FICHE}", benchmark="> 5–10 % selon secteur",
       requested=True)
def r02_4(d):
    return div(d["EBE"], d["CA"], "CA")


@ratio("R02.5", "Marge d'exploitation", family=F2, formula="RE / CA", unit=Unit.PCT,
       sense=UP, priority=P1, source=f"{PGE3} ; {COURS_FR} ; {TD_PGE2}", benchmark="> 0 %")
def r02_5(d):
    return div(d["RE"], d["CA"], "CA")


@ratio("R02.6", "Marge nette", family=F2, formula="RN / CA", unit=Unit.PCT,
       sense=UP, priority=P1, source=COURS_FR, benchmark="> 0 %")
def r02_6(d):
    return div(d["RN"], d["CA"], "CA")


@ratio("R02.7", "Poids des charges de personnel dans la VA", family=F2, formula="(SAL + CHSOC) / VA", unit=Unit.PCT,
       sense=DOWN, priority=P2, source=f"{COURS_FR} ; {TD_PGE2}", benchmark="< 70–80 % ; > 100 % = alerte")
def r02_7(d):
    return (d["SAL"] + d["CHSOC"]) / positive(d["VA"], "valeur ajoutée")


@ratio("R02.8", "Charges de personnel / CA", family=F2, formula="(SAL + CHSOC) / CA", unit=Unit.PCT,
       sense=DOWN, priority=P3, source=STD)
def r02_8(d):
    return div(d["SAL"] + d["CHSOC"], d["CA"], "CA")


@ratio("R02.9", "Charges externes / CA", family=F2, formula="ACE / CA", unit=Unit.PCT,
       sense=DOWN, priority=P3, source=STD)
def r02_9(d):
    return div(d["ACE"], d["CA"], "CA")


# ---------------------------------------------------------------- 3. Rentabilité des capitaux
F3 = "3. Rentabilité des capitaux"


@ratio("R03.1", "Rentabilité des capitaux propres (ROE)", family=F3, formula="RN / CP", unit=Unit.PCT,
       sense=UP, priority=P1, source=f"{COURS_FR} ; {TD_PGE2}", benchmark="> 8–12 %")
def r03_1(d):
    return d["RN"] / positive(d["CP"], "capitaux propres")


@ratio("R03.2", "Rentabilité économique après impôt (Ka)", family=F3, formula="NOPAT / ACTIF_ECO", unit=Unit.PCT,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {TD_PGE2} (« ROA »)", benchmark="> coût de la dette")
def r03_2(d):
    return d["NOPAT"] / positive(d["ACTIF_ECO"], "actif économique")


@ratio("R03.3", "ROCE avant impôt", family=F3, formula="RE / CAP_EMPL", unit=Unit.PCT,
       sense=UP, priority=P1, source=PGE3, benchmark="> 10–15 %")
def r03_3(d):
    return d["RE"] / positive(d["CAP_EMPL"], "capital employé")


@ratio("R03.4", "ROCE après impôt − WACC (création de valeur)", family=F3, formula="NOPAT / CAP_EMPL − WACC",
       unit=Unit.PCT, sense=UP, priority=P2, source=PGE3, benchmark="> 0")
def r03_4(d):
    return d["NOPAT"] / positive(d["CAP_EMPL"], "capital employé") - d.param("WACC")


@ratio("R03.5", "Rotation de l'actif économique", family=F3, formula="CA / ACTIF_ECO", unit=Unit.MULTIPLE,
       sense=UP, priority=P3, source=COURS_FR)
def r03_5(d):
    return d["CA"] / positive(d["ACTIF_ECO"], "actif économique")


@ratio("R03.6", "Coût apparent de la dette (Kd)", family=F3, formula="INT / DETTES_FIN", unit=Unit.PCT,
       sense=DOWN, priority=P3, source=COURS_FR)
def r03_6(d):
    return div(d["INT"], d["DETTES_FIN"], "dettes financières")


@ratio("R03.7", "Effet de levier financier", family=F3,
       formula="(Ka − INT × (1 − TAUX_IS) / DETTES_FIN) × DETTES_FIN / CP", unit=Unit.PCT,
       sense=UP, priority=P3, source=COURS_FR, benchmark="> 0")
def r03_7(d):
    dettes = d["DETTES_FIN"]
    cp = positive(d["CP"], "capitaux propres")
    if dettes == 0:
        return 0.0  # pas de dette : pas d'effet de levier
    ka = d["NOPAT"] / positive(d["ACTIF_ECO"], "actif économique")
    kd = d["INT"] * (1 - d.param("TAUX_IS")) / dettes
    return (ka - kd) * dettes / cp


@ratio("R03.8", "Rentabilité de l'actif (ROA)", family=F3, formula="RN / TOTAL_ACTIF", unit=Unit.PCT,
       sense=UP, priority=P3, source=STD)
def r03_8(d):
    return div(d["RN"], d["TOTAL_ACTIF"], "total actif")


# ---------------------------------------------------------------- 4. Point mort
F4 = "4. Risque d'exploitation (point mort)"


def _seuil(d, charges_fixes):
    return charges_fixes / positive(d["TAUX_MCV"], "taux de marge sur coûts variables")


@ratio("R04.1", "Seuil de rentabilité (point mort)", family=F4, formula="CH_FIXES / TAUX_MCV", unit=Unit.EUR,
       sense=DOWN, priority=P2, source=f"{COURS_FR} ; {PGE3} ; {TD_PGE2}", benchmark="< CA réalisé")
def r04_1(d):
    return _seuil(d, d["CH_FIXES"])


@ratio("R04.2", "Marge de sécurité", family=F4, formula="(CA − R04.1) / CA", unit=Unit.PCT,
       sense=UP, priority=P1, source=COURS_FR, benchmark="> 10–20 % ; < 0 = sous le point mort")
def r04_2(d):
    return div(d["CA"] - _seuil(d, d["CH_FIXES"]), d["CA"], "CA")


@ratio("R04.3", "Levier opérationnel (élasticité E)", family=F4, formula="CA / (CA − R04.1)", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P2, source=f"{PGE3} ; {COURS_FR} ; {TD_PGE2}")
def r04_3(d):
    return div(d["CA"], d["CA"] - _seuil(d, d["CH_FIXES"]), "écart au point mort")


@ratio("R04.4", "Point mort en jours", family=F4, formula="R04.1 / CA × JOURS", unit=Unit.DAYS,
       sense=DOWN, priority=P3, source=COURS_FR, benchmark="< 365 j")
def r04_4(d):
    return div(_seuil(d, d["CH_FIXES"]), d["CA"], "CA") * d.param("JOURS")


@ratio("R04.5", "Seuil de rentabilité global (CA**)", family=F4, formula="(CH_FIXES + CFIN) / TAUX_MCV",
       unit=Unit.EUR, sense=DOWN, priority=P3, source=f"{COURS_FR} ; {TD_PGE2}")
def r04_5(d):
    return _seuil(d, d["CH_FIXES"] + d["CFIN"])


@ratio("R04.6", "Élasticité globale E′ (levier financier)", family=F4, formula="CA / (CA − R04.5)",
       unit=Unit.MULTIPLE, sense=DOWN, priority=P3, source=f"{COURS_FR} ; {TD_PGE2}")
def r04_6(d):
    return div(d["CA"], d["CA"] - _seuil(d, d["CH_FIXES"] + d["CFIN"]), "écart au point mort global")


# ---------------------------------------------------------------- 5. Structure financière
F5 = "5. Structure financière & endettement"


@ratio("R05.1", "Ratio de solvabilité (autonomie)", family=F5, formula="CP / TOTAL_PASSIF", unit=Unit.PCT,
       sense=UP, priority=P1, source=f"{COURS_FR} ; {TD_PGE2}", benchmark="≥ 20 % (banques : 20 % à 1/3)")
def r05_1(d):
    return div(d["CP"], d["TOTAL_PASSIF"], "total passif")


@ratio("R05.2", "Gearing (dettes financières / CP)", family=F5, formula="DETTES_FIN / CP", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P1, source=f"{COURS_FR} ; {FICHE}", benchmark="< 1", requested=True)
def r05_2(d):
    return d["DETTES_FIN"] / positive(d["CP"], "capitaux propres")


@ratio("R05.3", "Endettement net / CP", family=F5, formula="DETTE_NETTE / CP", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P2, source=STD, benchmark="< 1")
def r05_3(d):
    return d["DETTE_NETTE"] / positive(d["CP"], "capitaux propres")


@ratio("R05.4", "Dette nette / EBE", family=F5, formula="DETTE_NETTE / EBE", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P1, source=f"{FICHE} ; {STD}", benchmark="< 3 ; > 4 = alerte", requested=True)
def r05_4(d):
    return d["DETTE_NETTE"] / positive(d["EBE"], "EBE")


@ratio("R05.5", "Capacité de remboursement", family=F5, formula="DETTES_FIN / CAF", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P2, source=STD, benchmark="< 3–4 ans")
def r05_5(d):
    return d["DETTES_FIN"] / positive(d["CAF"], "CAF")


@ratio("R05.6", "Couverture des intérêts", family=F5, formula="RE / INT", unit=Unit.MULTIPLE,
       sense=UP, priority=P2, source=STD, benchmark="> 3")
def r05_6(d):
    return div(d["RE"], d["INT"], "charge d'intérêts")


@ratio("R05.7", "Poids des frais financiers", family=F5, formula="CFIN / EBE", unit=Unit.PCT,
       sense=DOWN, priority=P3, source=STD, benchmark="< 25–30 %")
def r05_7(d):
    return d["CFIN"] / positive(d["EBE"], "EBE")


@ratio("R05.8", "Taux d'endettement global", family=F5, formula="TOTAL_DETTES / TOTAL_PASSIF", unit=Unit.PCT,
       sense=DOWN, priority=P3, source=COURS_FR, benchmark="< 60–70 %")
def r05_8(d):
    return div(d["TOTAL_DETTES"], d["TOTAL_PASSIF"], "total passif")


@ratio("R05.9", "Capitaux propres / capital social (alerte légale < 0,5)", family=F5, formula="CP / CAPITAL",
       unit=Unit.MULTIPLE, sense=UP, priority=P1, source=f"{STD} (art. L223-42 / L225-248 C. com.)",
       benchmark="≥ 0,5")
def r05_9(d):
    return div(d["CP"], d["CAPITAL"], "capital social")


@ratio("R05.10", "Variation des capitaux propres", family=F5, formula="(CP − CP_N1) / |CP_N1|", unit=Unit.PCT,
       sense=UP, priority=P3, source=STD, benchmark="≥ 0")
def r05_10(d):
    return div(d["CP"] - d["CP_N1"], abs(d["CP_N1"]), "capitaux propres N-1")


# ---------------------------------------------------------------- 6. Liquidité
F6 = "6. Liquidité (approche patrimoniale)"


@ratio("R06.1", "Fonds de roulement patrimonial", family=F6, formula="ACTIF_CIRC − DETTES_1AN", unit=Unit.EUR,
       sense=UP, priority=P2, source=COURS_FR, benchmark="> 0")
def r06_1(d):
    return d["ACTIF_CIRC"] - d["DETTES_1AN"]


@ratio("R06.2", "Liquidité générale", family=F6, formula="(STOCKS + ACTIF_1AN + TRESO) / DETTES_1AN",
       unit=Unit.MULTIPLE, sense=UP, priority=P1, source=f"{COURS_FR} ; {TD_PGE2}", benchmark="> 1")
def r06_2(d):
    return div(d["STOCKS"] + d["ACTIF_1AN"] + d["TRESO"], d["DETTES_1AN"], "dettes à moins d'un an")


@ratio("R06.3", "Liquidité réduite", family=F6, formula="(ACTIF_1AN + TRESO) / DETTES_1AN", unit=Unit.MULTIPLE,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {TD_PGE2}", benchmark="≥ 0,8")
def r06_3(d):
    return div(d["ACTIF_1AN"] + d["TRESO"], d["DETTES_1AN"], "dettes à moins d'un an")


@ratio("R06.4", "Liquidité immédiate", family=F6, formula="TRESO / DETTES_1AN", unit=Unit.MULTIPLE,
       sense=UP, priority=P2, source=f"{COURS_FR} ; {TD_PGE2}")
def r06_4(d):
    return div(d["TRESO"], d["DETTES_1AN"], "dettes à moins d'un an")


# ---------------------------------------------------------------- 7. BFR
F7 = "7. Cycle d'exploitation & BFR"


@ratio("R07.1", "BFR d'exploitation", family=F7, formula="STOCKS + CLIENTS − FOURN", unit=Unit.EUR,
       sense=NEUTRAL, priority=P1, source=f"{PGE3} ; {FICHE}", requested=True)
def r07_1(d):
    return d["BFR_EXP"]


@ratio("R07.2", "BFR d'exploitation en jours de CA", family=F7, formula="BFR_EXP / CA × JOURS", unit=Unit.DAYS,
       sense=DOWN, priority=P1, source=f"{PGE3} ; {FICHE}", requested=True)
def r07_2(d):
    return div(d["BFR_EXP"], d["CA"], "CA") * d.param("JOURS")


@ratio("R07.3", "Délai clients (DSO)", family=F7, formula="CLIENTS / (CA × COEF_TVA) × JOURS", unit=Unit.DAYS,
       sense=DOWN, priority=P1, source=PGE3, benchmark="≤ 60 j (LME)")
def r07_3(d):
    return div(d["CLIENTS"], d["CA"] * d.param("COEF_TVA"), "CA TTC") * d.param("JOURS")


@ratio("R07.4", "Délai fournisseurs (DPO)", family=F7, formula="FOURN / ((ACH_M + ACH_MP + ACE) × COEF_TVA) × JOURS",
       unit=Unit.DAYS, sense=DOWN, priority=P2, source=PGE3, benchmark="≤ 60 j (LME)")
def r07_4(d):
    achats = (d["ACH_M"] + d["ACH_MP"] + d["ACE"]) * d.param("COEF_TVA")
    return div(d["FOURN"], achats, "achats TTC") * d.param("JOURS")


@ratio("R07.5", "Rotation des stocks (jours)", family=F7, formula="STOCKS / CONSO × JOURS", unit=Unit.DAYS,
       sense=DOWN, priority=P2, source=PGE3)
def r07_5(d):
    return div(d["STOCKS"], d["CONSO"], "achats consommés") * d.param("JOURS")


@ratio("R07.6", "Variation du BFR d'exploitation", family=F7, formula="BFR_EXP − BFR_EXP_N1", unit=Unit.EUR,
       sense=NEUTRAL, priority=P2, source=PGE3)
def r07_6(d):
    return d["DELTA_BFR"]


@ratio("R07.7", "Variation des dettes fournisseurs", family=F7, formula="(FOURN − FOURN_N1) / FOURN_N1",
       unit=Unit.PCT, sense=NEUTRAL, priority=P3, source=STD)
def r07_7(d):
    return div(d["FOURN"] - d["FOURN_N1"], d["FOURN_N1"], "dettes fournisseurs N-1")


# ---------------------------------------------------------------- 8. Flux de trésorerie
F8 = "8. Flux de trésorerie & autofinancement"


@ratio("R08.1", "Capacité d'autofinancement (CAF)", family=F8, formula="CAF (méthode soustractive PCG)",
       unit=Unit.EUR, sense=UP, priority=P1, source=f"{COURS_FR} ; plaquettes comptables", benchmark="> 0")
def r08_1(d):
    return d["CAF"]


@ratio("R08.2", "CAF / CA", family=F8, formula="CAF / CA", unit=Unit.PCT, sense=UP, priority=P2, source=STD,
       benchmark="> 5 %")
def r08_2(d):
    return div(d["CAF"], d["CA"], "CA")


@ratio("R08.3", "Free cash flow", family=F8, formula="NOPAT + DOT_AM − DELTA_BFR − CAPEX", unit=Unit.EUR,
       sense=UP, priority=P1, source=PGE3, benchmark="> 0")
def r08_3(d):
    return d["FCF"]


@ratio("R08.4", "Conversion de l'EBE en cash", family=F8, formula="(EBE − DELTA_BFR − CAPEX) / EBE", unit=Unit.PCT,
       sense=UP, priority=P3, source=STD, benchmark="> 50–70 %")
def r08_4(d):
    ebe = positive(d["EBE"], "EBE")
    return (ebe - d["DELTA_BFR"] - d["CAPEX"]) / ebe


@ratio("R08.5", "Taux d'investissement", family=F8, formula="CAPEX / CA", unit=Unit.PCT, sense=NEUTRAL,
       priority=P3, source=STD)
def r08_5(d):
    return div(d["CAPEX"], d["CA"], "CA")


@ratio("R08.6", "Investissements / dotations", family=F8, formula="CAPEX / DOT_AM", unit=Unit.MULTIPLE, sense=UP,
       priority=P3, source=STD, benchmark="≥ 1")
def r08_6(d):
    return div(d["CAPEX"], d["DOT_AM"], "dotations aux amortissements")


@ratio("R08.7", "Taux de vétusté des immobilisations", family=F8, formula="AMORT_CORP / IMMO_CORP", unit=Unit.PCT,
       sense=DOWN, priority=P2, source=STD, benchmark="< 70 %")
def r08_7(d):
    return div(d["AMORT_CORP"], d["IMMO_CORP"], "immobilisations corporelles brutes")


@ratio("R08.8", "Taux de distribution", family=F8, formula="DIV / RN_N1", unit=Unit.PCT, sense=NEUTRAL,
       priority=P3, source=STD)
def r08_8(d):
    return d["DIV"] / positive(d["RN_N1"], "résultat net N-1")


# ---------------------------------------------------------------- 9. Valorisation
F9 = "9. Valorisation & décision d'acquisition"


@ratio("R09.1", "Prix / EBE", family=F9, formula="PRIX / EBE", unit=Unit.MULTIPLE, sense=DOWN, priority=P1,
       source=FICHE, benchmark="PME : souvent 4× à 7× (à valider)", requested=True)
def r09_1(d):
    prix = d.param("PRIX")
    return prix / positive(d["EBE"], "EBE")


@ratio("R09.2", "Valeur d'entreprise / EBE", family=F9, formula="(PRIX + DETTE_NETTE) / EBE", unit=Unit.MULTIPLE,
       sense=DOWN, priority=P2, source=f"{FICHE} ; {STD}")
def r09_2(d):
    prix = d.param("PRIX")
    return (prix + d["DETTE_NETTE"]) / positive(d["EBE"], "EBE")


@ratio("R09.3", "Prix / résultat net (PER)", family=F9, formula="PRIX / RN", unit=Unit.MULTIPLE, sense=DOWN,
       priority=P3, source=STD)
def r09_3(d):
    prix = d.param("PRIX")
    return prix / positive(d["RN"], "résultat net")


@ratio("R09.4", "Prix / capitaux propres", family=F9, formula="PRIX / CP", unit=Unit.MULTIPLE, sense=NEUTRAL,
       priority=P3, source=STD)
def r09_4(d):
    prix = d.param("PRIX")
    return prix / positive(d["CP"], "capitaux propres")


@ratio("R09.5", "VAN du projet de reprise", family=F9, formula="Σ FCF_PREV_t / (1 + WACC)^t − PRIX", unit=Unit.EUR,
       sense=UP, priority=P2, source=PGE3, benchmark="≥ 0")
def r09_5(d):
    from .finance import npv
    flows = d.param("FCF_PREV")
    return npv(d.param("WACC"), [-d.param("PRIX"), *flows])


# ---------------------------------------------------------------- 10. Startup / trésorerie
F10 = "10. Indicateurs startup & trésorerie"


@ratio("R10.1", "Burn rate mensuel", family=F10, formula="max(0, −FCF) / 12", unit=Unit.EUR, sense=DOWN,
       priority=P2, source=STD)
def r10_1(d):
    return max(0.0, -d["FCF"]) / 12


@ratio("R10.2", "Runway (autonomie de trésorerie)", family=F10, formula="TRESO / burn rate mensuel",
       unit=Unit.MONTHS, sense=UP, priority=P2, source=STD, benchmark="> 12–18 mois")
def r10_2(d):
    burn = max(0.0, -d["FCF"]) / 12
    if burn == 0:
        raise NotSignificant("aucune consommation de trésorerie (FCF ≥ 0)")
    return d["TRESO"] / burn


@ratio("R10.3", "Trésorerie nette", family=F10, formula="TRESO − CBC", unit=Unit.EUR, sense=UP, priority=P1,
       source=f"{COURS_FR} ; {STD}", benchmark="> 0")
def r10_3(d):
    return d["TRESO"] - d["CBC"]


@ratio("R10.4", "Trésorerie en jours de charges", family=F10, formula="TRESO / CHARGES_DECAISS × JOURS",
       unit=Unit.DAYS, sense=UP, priority=P3, source=STD, benchmark="> 30 j")
def r10_4(d):
    return div(d["TRESO"], d["CHARGES_DECAISS"], "charges décaissables") * d.param("JOURS")
