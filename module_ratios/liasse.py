"""Passage de la sortie de module_extraction (codes de la liasse) aux données d'entrée des ratios.

Les données N-1 sont lues sur la liasse de l'exercice précédent quand elle est fournie : sans elle, les ratios
qui en dépendent sortent en status="missing".
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .fields import DEFAULT_PARAMS
from .model import Datum
from .registry import AGGREGATES, Context, MissingData, NotSignificant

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
    "TRANSFERTS": ("compte_resultat", "valeur", ("A1",)),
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
    "CBC": ("passif", "valeur", ("EH",)),
    # --- Annexes (2054 / 2057 / 2058-C / 2059-E) ---
    "CAPEX": ("annexes", "valeur", ("ØJ",)),
    "ACTIF_1AN": ("annexes", "valeur", ("VU",)),
    "DETTES_1AN": ("annexes", "valeur", ("VZ",)),
    "DIV": ("annexes", "valeur", ("ZE",)),
    "EFF": ("annexes", "valeur", ("YP",)),
}


# Régime simplifié (2033-A / B / C / E) : seules les correspondances exactes avec le réel normal.
# Les données sans équivalent (ex. 156 regroupe tous les emprunts) sont absentes : leurs ratios sortent en "missing".
MAPPING_SIMPLIFIE: dict[str, tuple[str, str, tuple[str, ...]]] = {
    # --- Compte de résultat (2033-B) ---
    "CA": ("compte_resultat", "valeur", ("210", "214", "218")),
    "VM": ("compte_resultat", "valeur", ("210",)),
    "ACH_M": ("compte_resultat", "valeur", ("234",)),
    "VAR_M": ("compte_resultat", "valeur", ("236",)),
    "PROD_STK": ("compte_resultat", "valeur", ("222",)),
    "PROD_IMM": ("compte_resultat", "valeur", ("224",)),
    "SUBV": ("compte_resultat", "valeur", ("226",)),
    "ACH_MP": ("compte_resultat", "valeur", ("238",)),
    "VAR_MP": ("compte_resultat", "valeur", ("240",)),
    "ACE": ("compte_resultat", "valeur", ("242",)),
    "IMPOTS": ("compte_resultat", "valeur", ("244",)),
    "SAL": ("compte_resultat", "valeur", ("250",)),
    "CHSOC": ("compte_resultat", "valeur", ("252",)),
    "DOT_AM": ("compte_resultat", "valeur", ("254",)),
    "DOT_PR": ("compte_resultat", "valeur", ("256",)),
    "AUTRES_CH": ("compte_resultat", "valeur", ("262",)),
    "RE": ("compte_resultat", "valeur", ("270",)),
    "PFIN": ("compte_resultat", "valeur", ("280",)),
    "CFIN": ("compte_resultat", "valeur", ("294",)),
    "IS": ("compte_resultat", "valeur", ("306",)),
    "RN": ("compte_resultat", "valeur", ("310",)),
    # --- Bilan actif (2033-A) ---
    "IMMO_BRUT": ("actif", "brut", ("044",)),
    "AMORT": ("actif", "amort", ("044",)),
    "IMMO_CORP": ("actif", "brut", ("028",)),
    "AMORT_CORP": ("actif", "amort", ("028",)),
    "STOCKS": ("actif", "net", ("050", "060")),
    "CLIENTS": ("actif", "net", ("068",)),
    "AUTRES_CR": ("actif", "net", ("072",)),
    "VMP": ("actif", "net", ("080",)),
    "DISPO": ("actif", "net", ("084",)),
    "ACTIF_CIRC": ("actif", "net", ("096",)),
    "TOTAL_ACTIF": ("actif", "net", ("110",)),
    # --- Bilan passif (2033-A) ---
    "CAPITAL": ("passif", "valeur", ("120",)),
    "CP": ("passif", "valeur", ("142",)),
    "PROV_RC": ("passif", "valeur", ("154",)),
    "AVANCES": ("passif", "valeur", ("164",)),
    "FOURN": ("passif", "valeur", ("166",)),
    "FISC_SOC": ("passif", "valeur", ("172",)),
    "PCA": ("passif", "valeur", ("174",)),
    "TOTAL_DETTES": ("passif", "valeur", ("176",)),
    "TOTAL_PASSIF": ("passif", "valeur", ("180",)),
    # --- Annexes (2033-C / 2033-E) ---
    "CAPEX": ("annexes", "valeur", ("492",)),
    "EFF": ("annexes", "valeur", ("376",)),
}

MAPPINGS = {"normal": MAPPING, "simplifie": MAPPING_SIMPLIFIE}


# donnée N-1 -> donnée de l'exercice précédent (EBE est un agrégat, recalculé sur la liasse N-1)
MAPPING_N1: dict[str, str] = {
    "CA_N1": "CA",
    "RN_N1": "RN",
    "EBE_N1": "EBE",
    "CP_N1": "CP",
    "STOCKS_N1": "STOCKS",
    "CLIENTS_N1": "CLIENTS",
    "FOURN_N1": "FOURN",
}


def _somme(bilan: Mapping[str, Any], section: str, column: str, codes: tuple[str, ...]) -> float | None:
    """Somme des lignes `codes` ; None si une ligne est absente de l'extraction (formulaire manquant...)."""
    values = [bilan.get(section, {}).get(code, {}).get(column) for code in codes]
    return None if any(v is None for v in values) else sum(values)


def _page(bilan: Mapping[str, Any], section: str, codes: tuple[str, ...]) -> int | None:
    """Page du PDF où la première ligne `codes` a été lue (traçabilité), None si inconnue."""
    return next((p for code in codes if (p := bilan.get(section, {}).get(code, {}).get("page"))), None)


def _donnees_exercice(bilan: Mapping[str, Any]) -> dict[str, dict]:
    return {
        key: {
            "value": _somme(bilan, section, column, codes),
            "code": " + ".join(codes),
            "document": bilan.get("fichier"),
            "page": _page(bilan, section, codes),
        }
        for key, (section, column, codes) in MAPPINGS[bilan.get("regime", "normal")].items()
    }


def _cloture_precedente(bilan: Mapping[str, Any]) -> str:
    year, rest = bilan["date_cloture"].split("-", 1)
    return f"{int(year) - 1}-{rest}"


def trouver_precedent(bilan: Mapping[str, Any], bilans: Iterable[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """La liasse de l'exercice précédent de la même entreprise parmi `bilans`, ou None."""
    if bilan["date_cloture"] is None:  # formulaire 2050 absent
        return None
    cloture = _cloture_precedente(bilan)
    return next((b for b in bilans if b["siret"] == bilan["siret"] and b["date_cloture"] == cloture), None)


def donnees_depuis_liasse(bilan: Mapping[str, Any], precedent: Mapping[str, Any] | None = None) -> dict[str, dict]:
    """Données d'entrée de `calculer` / `calculer_tout`, avec le code liasse et le document source de chaque valeur.

    `precedent` est la liasse de l'exercice N-1 (même SIRET, clôture un an avant) : elle fournit les données *_N1.
    """
    data = _donnees_exercice(bilan)
    if precedent is None:
        return data
    if precedent["siret"] != bilan["siret"] or precedent["date_cloture"] != _cloture_precedente(bilan):
        raise ValueError(f"{precedent['fichier']} n'est pas l'exercice précédent de {bilan['fichier']}")
    data_n1 = _donnees_exercice(precedent)
    ctx = Context({k: Datum.coerce(v) for k, v in data_n1.items()}, dict(DEFAULT_PARAMS))
    for key, source in MAPPING_N1.items():
        if source in AGGREGATES:
            try:
                value = AGGREGATES[source].func(ctx)
            except (MissingData, NotSignificant):
                value = None  # donnée N-1 absente : le ratio sortira en "missing"
            data[key] = {"value": value, "code": AGGREGATES[source].formula,
                         "document": precedent.get("fichier"), "note": "calculé sur la liasse N-1"}
        else:
            data[key] = data_n1[source]
    return data
