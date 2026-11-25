"""Données de test partagées.

`entreprise_saine` est une PME fictive aux montants ronds : chaque ratio peut se recalculer à la main.
Valeurs clés (calculées à la main, utilisées dans les tests) :
    VA = 500 000 ; EBE = 200 000 ; CAF = 155 000 ; NOPAT = 112 500
    BFR = 200 000 (N-1 : 150 000) ; variation du BFR = 50 000 ; FCF = 32 500
    dettes financières = 300 000 ; trésorerie = 180 000 ; dette nette = 120 000
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENTREPRISE_A = {2022: ROOT / "testing_doc" / "BILAN 2021  2022.pdf", 2023: ROOT / "testing_doc" / "BILAN 2022  2023.pdf"}


def poppler_disponible() -> bool:
    """pdftotext de poppler (option -bbox) : nécessaire aux tests qui lisent les vrais PDF."""
    exe = shutil.which("pdftotext")
    if not exe:
        return False
    # le pdftotext fourni avec Git pour Windows est xpdf : il ne connaît pas -bbox
    aide = subprocess.run([exe, "-h"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "-bbox" in aide.stdout + aide.stderr

ENTREPRISE_SAINE = {
    # --- Compte de résultat ---
    "CA": 1_000_000, "CA_N1": 800_000,
    "VM": 0, "ACH_M": 0, "VAR_M": 0,           # pas de négoce : marge commerciale nulle
    "PROD_STK": 0, "PROD_IMM": 0,              # production = CA
    "SUBV": 0, "REPRISES": 0, "TRANSFERTS": 0, "AUTRES_PR": 0,
    "ACH_MP": 300_000, "VAR_MP": 0, "ACE": 200_000,
    "IMPOTS": 20_000, "SAL": 200_000, "CHSOC": 80_000,
    "DOT_AM": 50_000, "DOT_PR": 0, "AUTRES_CH": 0,
    "RE": 150_000,
    "PFIN": 0, "REP_FIN": 0, "INT": 10_000, "DOT_FIN": 0, "CFIN": 10_000,
    "RCAI": 140_000,
    "PEXC_CAP": 0, "REP_EXC": 0, "CEXC_CAP": 0, "DOT_EXC": 0,
    "IS": 35_000, "RN": 105_000, "RN_N1": 84_000,
    "EBE_N1": 160_000, "CB": 0, "DIV": 20_000, "EFF": 10,
    # --- Bilan ---
    "IMMO_BRUT": 600_000, "AMORT": 200_000, "IMMO_CORP": 500_000, "AMORT_CORP": 200_000,
    "STOCKS": 100_000, "STOCKS_N1": 80_000,
    "CLIENTS": 200_000, "CLIENTS_N1": 160_000,
    "AUTRES_CR": 20_000, "VMP": 0, "DISPO": 180_000,
    "ACTIF_CIRC": 500_000, "TOTAL_ACTIF": 900_000,
    "CAPITAL": 100_000, "CP": 400_000, "CP_N1": 320_000, "AUTRES_FP": 0, "PROV_RC": 0,
    "EMPR_OBLIG": 0, "EMPR_ETAB": 300_000, "CBC": 0, "EMPR_DIV": 0,
    "AVANCES": 0, "FOURN": 100_000, "FOURN_N1": 90_000, "FISC_SOC": 100_000,
    "DETTES_IMMO": 0, "AUTRES_DETTES": 0, "PCA": 0,
    "TOTAL_DETTES": 500_000, "TOTAL_PASSIF": 900_000,
    # --- Annexes ---
    "ACTIF_1AN": 220_000, "DETTES_1AN": 250_000, "CAPEX": 80_000,
}


@pytest.fixture
def entreprise_saine() -> dict:
    """Copie neuve à chaque test : un test peut la modifier sans gêner les autres."""
    return dict(ENTREPRISE_SAINE)


@pytest.fixture
def app_vide(tmp_path, monkeypatch):
    """L'API de l'interface sur une base et un dossier de PDF temporaires (la base locale n'est jamais touchée)."""
    if not poppler_disponible():
        pytest.skip("poppler (pdftotext -bbox) introuvable")
    from app.backend import main, store
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "valexia.db")
    monkeypatch.setattr(store, "PDF_DIR", tmp_path / "pdfs")
    store.init()
    return main, store


def importer(main, chemins, company_id=None, replace=False) -> list[dict]:
    """Importe des PDF par l'API, comme le dépôt de fichiers de l'interface ; renvoie le résultat de chaque fichier."""
    from starlette.datastructures import UploadFile
    fichiers = [open(c, "rb") for c in chemins]
    try:
        res = main.upload([UploadFile(file=f, filename=Path(c).name) for f, c in zip(fichiers, chemins)],
                          company_id=company_id, replace=replace)
    finally:
        for f in fichiers:
            f.close()
    return res["results"]
