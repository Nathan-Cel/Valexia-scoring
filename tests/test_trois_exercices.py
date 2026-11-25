"""Série des 3 derniers exercices (SCRUM-93) : présents, même entreprise, comparables."""
from __future__ import annotations

import pytest

from module_controles import derniers_exercices, verifier_exercices


def liasse(cloture="2023-12-31", siret="12345678900011", duree=12, regime="normal"):
    return {"fichier": f"bilan_{cloture[:4]}.pdf", "siret": siret, "date_cloture": cloture,
            "exercice": int(cloture[:4]), "duree_mois": duree, "regime": regime}


def serie(*annees, **kw):
    return [liasse(f"{a}-12-31", **kw) for a in annees]


def par_id(resultats):
    return {r.id: r for r in resultats}


def echecs(resultats):
    return {r.id for r in resultats if r.passed is False}


# ---------------------------------------------------------------- série complète


def test_trois_exercices_complets_et_comparables():
    resultats = verifier_exercices(serie(2021, 2022, 2023))
    assert echecs(resultats) == set()
    assert set(par_id(resultats)) == {"meme_entreprise", "exercices_presents", "duree_12_mois", "meme_date_cloture",
                                      "meme_regime"}


def test_seuls_les_3_derniers_exercices_comptent():
    bilans = serie(2018, 2019, 2021, 2022, 2023)
    assert [b["exercice"] for b in derniers_exercices(bilans)] == [2021, 2022, 2023]
    # 2018 (régime simplifié, 6 mois) est hors de la série : il ne rend rien non comparable
    bilans[0].update(regime="simplifie", duree_mois=6)
    assert echecs(verifier_exercices(bilans)) == set()


def test_ordre_d_import_indifferent():
    assert echecs(verifier_exercices(serie(2023, 2021, 2022))) == set()


# ---------------------------------------------------------------- exercices manquants


def test_exercice_le_plus_ancien_manquant():
    r = par_id(verifier_exercices(serie(2022, 2023)))["exercices_presents"]
    assert r.passed is False and r.niveau == "warning"
    assert r.detail == "2 exercice(s) sur les 3 attendus ; liasse(s) manquante(s) : clôture(s) 31/12/2021"


def test_trou_au_milieu_de_la_serie():
    r = par_id(verifier_exercices(serie(2021, 2023)))["exercices_presents"]
    assert r.passed is False
    assert "31/12/2022" in r.detail


def test_un_seul_exercice():
    r = par_id(verifier_exercices(serie(2023)))["exercices_presents"]
    assert "1 exercice(s) sur les 3" in r.detail and "31/12/2021, 31/12/2022" in r.detail


def test_aucune_liasse():
    assert echecs(verifier_exercices([])) == {"exercices_presents"}


# ---------------------------------------------------------------- même entreprise


def test_liasses_de_deux_entreprises():
    bilans = serie(2022, 2023) + [liasse("2021-12-31", siret="99999999900011")]
    r = par_id(verifier_exercices(bilans))["meme_entreprise"]
    assert r.passed is False and r.niveau == "error"


def test_siege_demenage_meme_entreprise():
    # même SIREN (9 premiers chiffres), autre établissement siège : c'est la même entreprise, à signaler
    bilans = serie(2022, 2023) + [liasse("2021-12-31", siret="12345678900099")]
    r = par_id(verifier_exercices(bilans))
    assert r["meme_entreprise"].passed is True
    assert r["meme_siret"].passed is False and r["meme_siret"].niveau == "warning"
    assert "12345678900099" in r["meme_siret"].detail


# ---------------------------------------------------------------- comparabilité


@pytest.mark.parametrize("duree, attendu", [(18, "2022 : 18 mois"), (None, "2022 : durée illisible")])
def test_exercice_qui_ne_dure_pas_12_mois(duree, attendu):
    bilans = serie(2021, 2022, 2023)
    bilans[1]["duree_mois"] = duree
    r = par_id(verifier_exercices(bilans))["duree_12_mois"]
    assert r.passed is False
    assert r.detail.startswith(attendu)


def test_changement_de_date_de_cloture():
    bilans = [liasse("2021-12-31"), liasse("2022-12-31"), liasse("2023-06-30", duree=6)]
    resultats = verifier_exercices(bilans)
    assert {"meme_date_cloture", "duree_12_mois"} <= echecs(resultats)


def test_changement_de_regime_fiscal():
    bilans = serie(2021, 2022, 2023)
    bilans[0]["regime"] = "simplifie"
    r = par_id(verifier_exercices(bilans))["meme_regime"]
    assert r.passed is False
    assert "2021 : régime simplifie" in r.detail


def test_liasse_sans_regime_lue_comme_regime_normal():
    bilans = serie(2021, 2022, 2023)
    del bilans[0]["regime"]
    assert par_id(verifier_exercices(bilans))["meme_regime"].passed is True
