"""Passage de la sortie de module_extraction (codes de la liasse 2050-2053) aux données d'entrée des ratios.

Seules les données lisibles sur une liasse 2050-2053 d'un exercice sont produites. Les autres (N-1, renvois,
annexes 2054/2057/2058, effectif) restent absentes : les ratios qui en dépendent sortent en status="missing".
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

# donnée -> (section de l'extraction, colonne, codes de la liasse sommés)
MAPPING: dict[str, tuple[str, str, tuple[str, ...]]] = {
    # --- Compte de résultat (2052 / 2053) ---
    "CA": ("compte_resultat", "valeur", ("FL",)),
    "VM": ("compte_resultat", "valeur", ("FC",)),
    "ACH_M": ("compte_resultat", "valeur", ("FS",)),
    "VAR_M": ("compte_resultat", "valeur", ("FT",)),
    "PROD_STK": ("compte_resultat", "valeur", ("FM",)),
    "PROD_IMM": ("compte_resultat", "valeur", ("FN",)),
    "SUBV": ("compte_resultat", "valeur", ("FO",)),
    "REPRISES": ("compte_resultat", "valeur", ("FP",)),
    "AUTRES_PR": ("compte_resultat", "valeur", ("FQ",)),
    "ACH_MP": ("compte_resultat", "valeur", ("FU",)),
    "VAR_MP": ("compte_resultat", "valeur", ("FV",)),
    "ACE": ("compte_resultat", "valeur", ("FW",)),
    "IMPOTS": ("compte_resultat", "valeur", ("FX",)),
    "SAL": ("compte_resultat", "valeur", ("FY",)),
    "CHSOC": ("compte_resultat", "valeur", ("FZ",)),
    "DOT_AM": ("compte_resultat", "valeur", ("GA",)),
    "DOT_PR": ("compte_resultat", "valeur", ("GB", "GC", "GD")),
    "AUTRES_CH": ("compte_resultat", "valeur", ("GE",)),
    "RE": ("compte_resultat", "valeur", ("GG",)),
    "PFIN": ("compte_resultat", "valeur", ("GP",)),
    "REP_FIN": ("compte_resultat", "valeur", ("GM",)),
    "INT": ("compte_resultat", "valeur", ("GR",)),
    "DOT_FIN": ("compte_resultat", "valeur", ("GQ",)),
    "CFIN": ("compte_resultat", "valeur", ("GU",)),
    "RCAI": ("compte_resultat", "valeur", ("GW",)),
    "PEXC_CAP": ("compte_resultat", "valeur", ("HB",)),
    "REP_EXC": ("compte_resultat", "valeur", ("HC",)),
    "CEXC_CAP": ("compte_resultat", "valeur", ("HF",)),
    "DOT_EXC": ("compte_resultat", "valeur", ("HG",)),
    "IS": ("compte_resultat", "valeur", ("HK",)),
    "RN": ("compte_resultat", "valeur", ("HN",)),
    # --- Bilan actif (2050) ---
    "IMMO_BRUT": ("actif", "brut", ("BJ",)),
    "AMORT": ("actif", "amort", ("BJ",)),
    "IMMO_CORP": ("actif", "brut", ("AN", "AP", "AR", "AT", "AV", "AX")),
    "AMORT_CORP": ("actif", "amort", ("AN", "AP", "AR", "AT", "AV", "AX")),
    "STOCKS": ("actif", "net", ("BL", "BN", "BP", "BR", "BT")),
    "CLIENTS": ("actif", "net", ("BX",)),
    "AUTRES_CR": ("actif", "net", ("BZ",)),
    "VMP": ("actif", "net", ("CD",)),
    "DISPO": ("actif", "net", ("CF",)),
    "ACTIF_CIRC": ("actif", "net", ("CJ",)),
    "TOTAL_ACTIF": ("actif", "net", ("CO",)),
    # --- Bilan passif (2051) ---
    "CAPITAL": ("passif", "valeur", ("DA",)),
    "CP": ("passif", "valeur", ("DL",)),
    "AUTRES_FP": ("passif", "valeur", ("DO",)),
    "PROV_RC": ("passif", "valeur", ("DR",)),
    "EMPR_OBLIG": ("passif", "valeur", ("DS", "DT")),
    "EMPR_ETAB": ("passif", "valeur", ("DU",)),
    "EMPR_DIV": ("passif", "valeur", ("DV",)),
    "AVANCES": ("passif", "valeur", ("DW",)),
    "FOURN": ("passif", "valeur", ("DX",)),
    "FISC_SOC": ("passif", "valeur", ("DY",)),
    "DETTES_IMMO": ("passif", "valeur", ("DZ",)),
    "AUTRES_DETTES": ("passif", "valeur", ("EA",)),
    "PCA": ("passif", "valeur", ("EB",)),
    "TOTAL_DETTES": ("passif", "valeur", ("EC",)),
    "TOTAL_PASSIF": ("passif", "valeur", ("EE",)),
}


def donnees_depuis_liasse(bilan: Mapping[str, Any]) -> dict[str, dict]:
    """Données d'entrée de `calculer` / `calculer_tout`, avec le code liasse et le document source de chaque valeur."""
    return {
        key: {
            "value": sum(bilan[section][code][column] for code in codes),
            "code": " + ".join(codes),
            "document": bilan.get("fichier"),
        }
        for key, (section, column, codes) in MAPPING.items()
    }
