"""Agrégats intermédiaires (SIG, CAF, BFR, FCF) recalculés à la main sur l'entreprise de test."""
from __future__ import annotations

import pytest

from module_ratios import AGGREGATES, DEFAULT_PARAMS, Datum
from module_ratios.registry import Context


def agregat(nom: str, data: dict) -> float:
    ctx = Context({k: Datum.coerce(v) for k, v in data.items()}, dict(DEFAULT_PARAMS))
    return AGGREGATES[nom].func(ctx)


@pytest.mark.parametrize("nom, attendu", [
    ("MARGE_COM", 0),            # pas de ventes de marchandises
    ("PROD", 1_000_000),         # (CA − VM) + production stockée + immobilisée
    ("VA", 500_000),             # 1 000 000 − 300 000 − 200 000
    ("EBE", 200_000),            # 500 000 − 20 000 − 200 000 − 80 000
    ("CAF", 155_000),            # RN 105 000 + dotations 50 000
    ("NOPAT", 112_500),          # RE 150 000 × (1 − 25 %)
    ("DETTES_FIN", 300_000),
    ("TRESO", 180_000),
    ("DETTE_NETTE", 120_000),    # 300 000 − 180 000
    ("BFR_EXP", 200_000),        # 100 000 + 200 000 − 100 000
    ("BFR_EXP_N1", 150_000),     # 80 000 + 160 000 − 90 000
    ("DELTA_BFR", 50_000),
    ("CAP_EMPL", 600_000),       # (600 000 − 200 000) + 200 000
    ("ACTIF_ECO", 700_000),      # 400 000 + 300 000
    ("CONSO", 300_000),
    ("FCF", 32_500),             # 112 500 + 50 000 − 50 000 − 80 000
])
def test_agregat(entreprise_saine, nom, attendu):
    assert agregat(nom, entreprise_saine) == pytest.approx(attendu)


def test_nopat_sans_impot_quand_resultat_negatif(entreprise_saine):
    # pas d'économie d'impôt fictive sur une perte
    entreprise_saine["RE"] = -40_000
    assert agregat("NOPAT", entreprise_saine) == -40_000


def test_caf_garde_les_transferts_de_charges(entreprise_saine):
    # FP contient 10 000 de reprises dont 4 000 de transferts : seules 6 000 sont retirées
    entreprise_saine.update(REPRISES=10_000, TRANSFERTS=4_000)
    assert agregat("CAF", entreprise_saine) == 155_000 - 6_000


def test_caf_neutralise_le_resultat_de_cession(entreprise_saine):
    entreprise_saine.update(PEXC_CAP=30_000, CEXC_CAP=10_000)  # plus-value de cession de 20 000
    assert agregat("CAF", entreprise_saine) == 155_000 - 20_000


def test_charges_fixes_et_variables_couvrent_les_charges(entreprise_saine):
    # avec PART_FIXE_ACE = 50 % : variables = 300 000 + 100 000 ; fixes = 100 000 + 20 000 + 280 000 + 50 000
    assert agregat("CH_VAR", entreprise_saine) == pytest.approx(400_000)
    assert agregat("CH_FIXES", entreprise_saine) == pytest.approx(450_000)
    assert agregat("TAUX_MCV", entreprise_saine) == pytest.approx(0.6)
