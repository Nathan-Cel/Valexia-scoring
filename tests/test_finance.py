"""Outils d'actualisation : VAN, TRI, délai de récupération actualisé."""
from __future__ import annotations

import pytest

from module_ratios.finance import discounted_payback, irr, npv


def test_van_taux_nul_est_la_somme_des_flux():
    assert npv(0, [-100, 30, 30, 50]) == pytest.approx(10)


def test_van_actualise_chaque_annee():
    assert npv(0.10, [-100, 110]) == pytest.approx(0)


def test_tri_annule_la_van():
    flux = [-1000, 300, 400, 500]
    taux = irr(flux)
    assert npv(taux, flux) == pytest.approx(0, abs=1e-6)


def test_tri_cas_simple():
    assert irr([-100, 110]) == pytest.approx(0.10)


def test_tri_introuvable():
    # aucun flux positif : la VAN ne change jamais de signe
    assert irr([-100, -10, -10]) is None


def test_delai_de_recuperation_avec_interpolation():
    # taux nul : 100 investis, 40 par an -> récupéré en 2,5 ans
    assert discounted_payback(0, [-100, 40, 40, 40]) == pytest.approx(2.5)


def test_delai_de_recuperation_jamais_atteint():
    assert discounted_payback(0.10, [-100, 10, 10]) is None
