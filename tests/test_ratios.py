"""Valeurs des ratios sur l'entreprise de test, comparées à un calcul à la main."""
from __future__ import annotations

import pytest

from module_ratios import Status, calculer

# (ratio, valeur attendue, calcul à la main)
ATTENDUS = [
    ("R01.1", 0.25, "(1 000 000 − 800 000) / 800 000"),
    ("R01.2", 0.25, "(200 000 − 160 000) / 160 000"),
    ("R01.3", 0.25, "(105 000 − 84 000) / 84 000"),
    ("R01.4", 100_000, "1 000 000 / 10 salariés"),
    ("R02.3", 0.5, "VA 500 000 / CA"),
    ("R02.4", 0.2, "EBE 200 000 / CA"),
    ("R02.5", 0.15, "RE 150 000 / CA"),
    ("R02.6", 0.105, "RN 105 000 / CA"),
    ("R02.7", 0.56, "280 000 / VA 500 000"),
    ("R03.1", 0.2625, "105 000 / 400 000"),
    ("R03.3", 0.25, "150 000 / capital employé 600 000"),
    ("R03.6", 10_000 / 300_000, "intérêts / dettes financières"),
    ("R04.1", 750_000, "charges fixes 450 000 / taux de MCV 0,6"),
    ("R04.2", 0.25, "(1 000 000 − 750 000) / 1 000 000"),
    ("R04.4", 273.75, "750 000 / 1 000 000 × 365"),
    ("R05.1", 400_000 / 900_000, "CP / total passif"),
    ("R05.2", 0.75, "300 000 / 400 000"),
    ("R05.3", 0.3, "dette nette 120 000 / 400 000"),
    ("R05.4", 0.6, "120 000 / EBE 200 000"),
    ("R05.5", 300_000 / 155_000, "dettes financières / CAF"),
    ("R05.6", 15, "RE 150 000 / intérêts 10 000"),
    ("R05.7", 0.05, "10 000 / 200 000"),
    ("R05.9", 4, "CP 400 000 / capital 100 000"),
    ("R05.10", 0.25, "(400 000 − 320 000) / 320 000"),
    ("R06.1", 250_000, "500 000 − 250 000"),
    ("R06.2", 2.0, "(100 000 + 220 000 + 180 000) / 250 000"),
    ("R06.3", 1.6, "(220 000 + 180 000) / 250 000"),
    ("R06.4", 0.72, "180 000 / 250 000"),
    ("R07.1", 200_000, "BFR d'exploitation"),
    ("R07.2", 73, "200 000 / 1 000 000 × 365"),
    ("R07.3", 200_000 / 1_200_000 * 365, "clients / CA TTC × 365"),
    ("R07.4", 100_000 / 600_000 * 365, "fournisseurs / (300 000 + 200 000) TTC × 365"),
    ("R07.5", 100_000 / 300_000 * 365, "stocks / achats consommés × 365"),
    ("R07.6", 50_000, "variation du BFR"),
    ("R08.1", 155_000, "CAF"),
    ("R08.3", 32_500, "FCF"),
    ("R08.4", 0.35, "(200 000 − 50 000 − 80 000) / 200 000"),
    ("R08.6", 1.6, "CAPEX 80 000 / dotations 50 000"),
    ("R08.7", 0.4, "200 000 / 500 000"),
    ("R08.8", 20_000 / 84_000, "dividendes / RN N-1"),
]


@pytest.mark.parametrize("rid, attendu, calcul", ATTENDUS, ids=[a[0] for a in ATTENDUS])
def test_valeur_du_ratio(entreprise_saine, rid, attendu, calcul):
    r = calculer(rid, entreprise_saine)
    assert r.status is Status.OK, r.message
    assert r.value == pytest.approx(attendu), calcul


def test_effet_de_levier_nul_sans_dette(entreprise_saine):
    entreprise_saine.update(EMPR_ETAB=0)
    r = calculer("R03.7", entreprise_saine)
    assert r.status is Status.OK
    assert r.value == 0


def test_couverture_des_interets_sans_interets(entreprise_saine):
    entreprise_saine["INT"] = 0
    assert calculer("R05.6", entreprise_saine).status is Status.NOT_SIGNIFICANT


def test_dette_nette_sur_ebe_negatif(entreprise_saine):
    entreprise_saine["SAL"] = 500_000   # EBE devient négatif
    assert calculer("R05.4", entreprise_saine).status is Status.NOT_SIGNIFICANT


def test_valorisation_absente_sans_prix(entreprise_saine):
    # PRIX n'est pas une donnée de la liasse : sans lui, la note de prix ne peut pas être calculée
    for rid in ("R09.1", "R09.2", "R09.3", "R09.4"):
        assert calculer(rid, entreprise_saine).status is Status.MISSING, rid


def test_valorisation_avec_prix(entreprise_saine):
    params = {"PRIX": 1_000_000}
    assert calculer("R09.1", entreprise_saine, params).value == pytest.approx(5.0)    # 1 000 000 / 200 000
    assert calculer("R09.2", entreprise_saine, params).value == pytest.approx(5.6)    # (1 000 000 + 120 000) / 200 000
    assert calculer("R09.4", entreprise_saine, params).value == pytest.approx(2.5)    # 1 000 000 / 400 000


def test_van_du_projet(entreprise_saine):
    # investissement 100, puis 60 et 60 à 10 % : −100 + 54,545… + 49,586… = 4,132…
    params = {"PRIX": 100, "WACC": 0.10, "FCF_PREV": [60, 60]}
    r = calculer("R09.5", entreprise_saine, params)
    assert r.status is Status.OK
    assert r.value == pytest.approx(-100 + 60 / 1.1 + 60 / 1.21)
