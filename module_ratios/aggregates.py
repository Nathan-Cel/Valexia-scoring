"""Agrégats intermédiaires (soldes intermédiaires de gestion, BFR, dettes...)."""
from __future__ import annotations

from .registry import aggregate, div


@aggregate("MARGE_COM", "Marge commerciale", "VM − (ACH_M + VAR_M)")
def marge_com(d):
    return d["VM"] - (d["ACH_M"] + d["VAR_M"])


@aggregate("PROD", "Production de l'exercice", "(CA − VM) + PROD_STK + PROD_IMM")
def production(d):
    return (d["CA"] - d["VM"]) + d["PROD_STK"] + d["PROD_IMM"]


@aggregate("VA", "Valeur ajoutée", "MARGE_COM + PROD − (ACH_MP + VAR_MP + ACE)")
def valeur_ajoutee(d):
    return d["MARGE_COM"] + d["PROD"] - (d["ACH_MP"] + d["VAR_MP"] + d["ACE"])


@aggregate("EBE", "Excédent brut d'exploitation", "VA + SUBV − IMPOTS − SAL − CHSOC")
def ebe(d):
    return d["VA"] + d["SUBV"] - d["IMPOTS"] - d["SAL"] - d["CHSOC"]


@aggregate("CAF", "Capacité d'autofinancement (méthode soustractive PCG)",
           "RN + (DOT_AM + DOT_PR + DOT_FIN + DOT_EXC) − (REPRISES − TRANSFERTS + REP_FIN + REP_EXC) "
           "− (PEXC_CAP − CEXC_CAP)")
def caf(d):
    dotations = d["DOT_AM"] + d["DOT_PR"] + d["DOT_FIN"] + d["DOT_EXC"]
    # les transferts de charges sont inclus dans FP mais ne sont pas des reprises : ils restent dans la CAF
    reprises = (d["REPRISES"] - d["TRANSFERTS"]) + d["REP_FIN"] + d["REP_EXC"]
    # neutralise le résultat de cession (approximation : HB et HF contiennent aussi d'autres opérations en capital)
    resultat_cession = d["PEXC_CAP"] - d["CEXC_CAP"]
    return d["RN"] + dotations - reprises - resultat_cession


@aggregate("NOPAT", "Résultat d'exploitation après impôt normatif", "RE × (1 − TAUX_IS) si RE > 0, sinon RE")
def nopat(d):
    re = d["RE"]
    return re * (1 - d.param("TAUX_IS")) if re > 0 else re


@aggregate("DETTES_FIN", "Dettes financières", "EMPR_OBLIG + EMPR_ETAB + EMPR_DIV")
def dettes_fin(d):
    return d["EMPR_OBLIG"] + d["EMPR_ETAB"] + d["EMPR_DIV"]


@aggregate("TRESO", "Trésorerie disponible", "DISPO + VMP")
def treso(d):
    return d["DISPO"] + d["VMP"]


@aggregate("DETTE_NETTE", "Dette financière nette", "DETTES_FIN − TRESO")
def dette_nette(d):
    return d["DETTES_FIN"] - d["TRESO"]


@aggregate("BFR_EXP", "BFR d'exploitation", "STOCKS + CLIENTS − FOURN")
def bfr_exp(d):
    return d["STOCKS"] + d["CLIENTS"] - d["FOURN"]


@aggregate("BFR_EXP_N1", "BFR d'exploitation N-1", "STOCKS_N1 + CLIENTS_N1 − FOURN_N1")
def bfr_exp_n1(d):
    return d["STOCKS_N1"] + d["CLIENTS_N1"] - d["FOURN_N1"]


@aggregate("DELTA_BFR", "Variation du BFR d'exploitation", "BFR_EXP − BFR_EXP_N1")
def delta_bfr(d):
    return d["BFR_EXP"] - d["BFR_EXP_N1"]


@aggregate("CAP_EMPL", "Capital employé", "(IMMO_BRUT − AMORT) + BFR_EXP")
def capital_employe(d):
    return (d["IMMO_BRUT"] - d["AMORT"]) + d["BFR_EXP"]


@aggregate("ACTIF_ECO", "Actif économique (financement)", "CP + DETTES_FIN")
def actif_eco(d):
    return d["CP"] + d["DETTES_FIN"]


@aggregate("CONSO", "Coût des achats consommés", "ACH_M + VAR_M + ACH_MP + VAR_MP")
def consommations(d):
    return d["ACH_M"] + d["VAR_M"] + d["ACH_MP"] + d["VAR_MP"]


@aggregate("CH_VAR", "Charges variables (hypothèse cours FR)", "CONSO + (1 − PART_FIXE_ACE) × ACE")
def charges_variables(d):
    return d["CONSO"] + (1 - d.param("PART_FIXE_ACE")) * d["ACE"]


@aggregate("CH_FIXES", "Charges fixes (hypothèse cours FR)", "PART_FIXE_ACE × ACE + IMPOTS + SAL + CHSOC + DOT_AM")
def charges_fixes(d):
    return d.param("PART_FIXE_ACE") * d["ACE"] + d["IMPOTS"] + d["SAL"] + d["CHSOC"] + d["DOT_AM"]


@aggregate("TAUX_MCV", "Taux de marge sur coûts variables", "(CA − CH_VAR) / CA")
def taux_mcv(d):
    return div(d["CA"] - d["CH_VAR"], d["CA"], "chiffre d'affaires")


@aggregate("FCF", "Free cash flow", "NOPAT + DOT_AM − DELTA_BFR − CAPEX")
def free_cash_flow(d):
    return d["NOPAT"] + d["DOT_AM"] - d["DELTA_BFR"] - d["CAPEX"]


@aggregate("CHARGES_DECAISS", "Charges d'exploitation décaissables",
           "CONSO + ACE + IMPOTS + SAL + CHSOC")
def charges_decaissables(d):
    return d["CONSO"] + d["ACE"] + d["IMPOTS"] + d["SAL"] + d["CHSOC"]
