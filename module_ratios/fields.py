"""Dictionnaire des données d'entrée et correspondance avec la liasse fiscale 2050-2059 (régime réel normal).

Les montants sont en euros. Les variations de stock et les productions stockées gardent leur signe liasse.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    label: str
    liasse: str


FIELDS: dict[str, Field] = {
    # --- Compte de résultat (2052 / 2053) ---
    "CA": Field("Chiffre d'affaires net", "2052 FL"),
    "CA_N1": Field("Chiffre d'affaires net N-1", "2052 FL (liasse N-1)"),
    "VM": Field("Ventes de marchandises", "2052 FC"),
    "ACH_M": Field("Achats de marchandises", "2052 FS"),
    "VAR_M": Field("Variation de stock de marchandises", "2052 FT"),
    "PROD_STK": Field("Production stockée", "2052 FM"),
    "PROD_IMM": Field("Production immobilisée", "2052 FN"),
    "SUBV": Field("Subventions d'exploitation", "2052 FO"),
    "REPRISES": Field("Reprises sur amortissements et provisions, transferts de charges", "2052 FP"),
    "TRANSFERTS": Field("dont transferts de charges", "2053 renvoi A1"),
    "AUTRES_PR": Field("Autres produits d'exploitation", "2052 FQ"),
    "ACH_MP": Field("Achats de matières premières et approvisionnements", "2052 FU"),
    "VAR_MP": Field("Variation de stock de matières premières", "2052 FV"),
    "ACE": Field("Autres achats et charges externes", "2052 FW"),
    "IMPOTS": Field("Impôts, taxes et versements assimilés", "2052 FX"),
    "SAL": Field("Salaires et traitements", "2052 FY"),
    "CHSOC": Field("Charges sociales", "2052 FZ"),
    "DOT_AM": Field("Dotations aux amortissements", "2052 GA"),
    "DOT_PR": Field("Dotations aux provisions d'exploitation", "2052 GB + GC + GD"),
    "AUTRES_CH": Field("Autres charges d'exploitation", "2052 GE"),
    "RE": Field("Résultat d'exploitation", "2052 GG"),
    "PFIN": Field("Total des produits financiers", "2052 GP"),
    "REP_FIN": Field("Reprises sur provisions financières", "2052 GM"),
    "INT": Field("Intérêts et charges assimilées", "2052 GR"),
    "DOT_FIN": Field("Dotations financières aux amortissements et provisions", "2052 GQ"),
    "CFIN": Field("Total des charges financières", "2052 GU"),
    "RCAI": Field("Résultat courant avant impôts", "2052 GW"),
    "PEXC_CAP": Field("Produits exceptionnels sur opérations en capital (dont cessions)", "2053 HB"),
    "REP_EXC": Field("Reprises sur provisions exceptionnelles", "2053 HC"),
    "CEXC_CAP": Field("Charges exceptionnelles sur opérations en capital (dont VNC cédées)", "2053 HF"),
    "DOT_EXC": Field("Dotations exceptionnelles aux amortissements et provisions", "2053 HG"),
    "IS": Field("Impôts sur les bénéfices", "2053 HK"),
    "RN": Field("Résultat net", "2053 HN"),
    "RN_N1": Field("Résultat net N-1", "2058-C ØD ou 2053 HN (liasse N-1)"),
    "EBE_N1": Field("EBE N-1", "Calculé sur la liasse N-1 ou SIG de la plaquette"),
    "CB": Field("Loyers de crédit-bail (mobilier + immobilier)", "2053 renvois HP + HQ"),
    "DIV": Field("Dividendes distribués", "2058-C ZE"),
    "EFF": Field("Effectif moyen", "2059-E YP"),
    # --- Bilan (2050 / 2051) ---
    "IMMO_BRUT": Field("Immobilisations brutes", "2050 BJ"),
    "AMORT": Field("Amortissements et dépréciations des immobilisations", "2050 BK"),
    "IMMO_CORP": Field("Immobilisations corporelles brutes", "2050 AN + AP + AR + AT + AV + AX"),
    "AMORT_CORP": Field("Amortissements des immobilisations corporelles", "2050 AO + AQ + AS + AU + AW + AY"),
    "STOCKS": Field("Stocks et en-cours nets", "2050 BL à BU, colonne Net"),
    "STOCKS_N1": Field("Stocks et en-cours nets N-1", "2050 colonne N-1"),
    "CLIENTS": Field("Clients et comptes rattachés nets", "2050 BX − BY"),
    "CLIENTS_N1": Field("Clients nets N-1", "2050 colonne N-1"),
    "AUTRES_CR": Field("Autres créances nettes", "2050 BZ − CA"),
    "VMP": Field("Valeurs mobilières de placement nettes", "2050 CD − CE"),
    "DISPO": Field("Disponibilités", "2050 CF"),
    "ACTIF_CIRC": Field("Total actif circulant net", "2050 CJ − CK"),
    "TOTAL_ACTIF": Field("Total actif net", "2050 CO − 1A"),
    "CAPITAL": Field("Capital social", "2051 DA"),
    "CP": Field("Capitaux propres", "2051 DL"),
    "CP_N1": Field("Capitaux propres N-1", "2051 DL (liasse N-1)"),
    "AUTRES_FP": Field("Autres fonds propres", "2051 DO"),
    "PROV_RC": Field("Provisions pour risques et charges", "2051 DR"),
    "EMPR_OBLIG": Field("Emprunts obligataires", "2051 DS + DT"),
    "EMPR_ETAB": Field("Emprunts et dettes auprès des établissements de crédit", "2051 DU"),
    "CBC": Field("dont concours bancaires courants", "2051 renvoi EH"),
    "EMPR_DIV": Field("Emprunts et dettes financières divers (dont comptes courants d'associés)", "2051 DV"),
    "AVANCES": Field("Avances et acomptes reçus", "2051 DW"),
    "FOURN": Field("Dettes fournisseurs", "2051 DX"),
    "FOURN_N1": Field("Dettes fournisseurs N-1", "2051 DX (liasse N-1)"),
    "FISC_SOC": Field("Dettes fiscales et sociales", "2051 DY"),
    "DETTES_IMMO": Field("Dettes sur immobilisations", "2051 DZ"),
    "AUTRES_DETTES": Field("Autres dettes", "2051 EA"),
    "PCA": Field("Produits constatés d'avance", "2051 EB"),
    "TOTAL_DETTES": Field("Total des dettes", "2051 EC"),
    "TOTAL_PASSIF": Field("Total passif", "2051 EE"),
    # --- Annexes (2054 / 2057 / 2059-E) ---
    "ACTIF_1AN": Field("Créances à moins d'un an", "2057 VU"),
    "DETTES_1AN": Field("Dettes à moins d'un an", "2057 VZ"),
    "CAPEX": Field("Acquisitions d'immobilisations de l'exercice", "2054 ØJ"),
}

# Paramètres d'analyse (hypothèses, pas des données comptables)
DEFAULT_PARAMS: dict[str, object] = {
    "TAUX_IS": 0.25,        # taux normal d'IS
    "COEF_TVA": 1.2,        # passage HT -> TTC pour DSO / DPO
    "PART_FIXE_ACE": 0.5,   # part fixe des charges externes (cours FR, ch. IV)
    "JOURS": 365,
    "WACC": None,           # coût du capital attendu : à fixer avec le porteur du projet
    "PRIX": None,           # prix d'acquisition (mémorandum du cédant)
    "FCF_PREV": None,       # liste de free cash flows prévisionnels (années 1..n) pour la VAN
}
