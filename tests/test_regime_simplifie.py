"""Régime simplifié (formulaires 2033) : lecture des codes numériques et correspondance avec les ratios.

Aucun PDF 2033 avec couche texte n'est disponible : ces tests simulent les mots renvoyés par pdftotext,
comme test_extraction_lecture.py, et une liasse simplifiée au format de module_extraction.
"""
from __future__ import annotations

import pytest

from module_extraction.extract import (ACTIF, ACTIF_SIMPLIFIE, COMPTE_RESULTAT_SIMPLIFIE, PASSIF_SIMPLIFIE,
                                       code_forms, code_words, first_value, numbers_after)
from module_ratios import Status, calculer, donnees_depuis_liasse
from module_ratios.liasse import MAPPING, MAPPING_SIMPLIFIE

CODES = {"120", "124", "126"}


def ligne(*mots, y=100.0):
    """(x_min, texte) -> mot (x_min, y_centre, x_max, texte), 3 pt par caractère."""
    return [(x, y, x + 3 * len(t), t) for x, t in mots]


# ---------------------------------------------------------------- codes numériques


def test_un_code_numerique_isole_est_un_code():
    mots = ligne((10, "120"), (80, "5000"))
    assert len(code_words(mots, "120")) == 1


def test_un_groupe_de_chiffres_colle_a_un_nombre_n_est_pas_un_code():
    # « 4 120 » : le « 120 » est la fin du montant, pas le code du capital social
    mots = ligne((80, "4"), (85, "120"))
    assert code_words(mots, "120") == []


def test_montant_qui_contient_un_code():
    # ligne 124 : montant « 4 120 » ; le « 120 » ne doit pas arrêter la lecture
    mots = ligne((10, "124"), (80, "4"), (85, "120"))
    assert first_value(mots, "124", CODES) == 4120


def test_lecture_s_arrete_au_code_suivant_bien_separe():
    mots = ligne((10, "120"), (50, "500"), (120, "124"), (160, "7"))
    assert [v for _, v in numbers_after(mots, "120", CODES)] == [500]


def test_code_absent_vaut_none():
    assert first_value(ligne((10, "124"), (50, "5")), "120", CODES) is None


def test_decimales_apres_milliers():
    # la fusion n'a pas cassé la lecture des décimales du régime réel : « 1 234,56 »
    mots = ligne((10, "FL"), (50, "1"), (55, "234,56"))
    assert [v for _, v in numbers_after(mots, "FL", {"FL"})] == [1234.56]


def test_les_codes_des_deux_regimes_ne_se_chevauchent_pas():
    # la traçabilité des pages range les deux régimes dans le même dictionnaire
    assert not set(ACTIF) & set(ACTIF_SIMPLIFIE)
    sections = {}
    for (section, code), form in code_forms().items():
        sections.setdefault(form, set()).add(code)
    assert sections["2033-A"] >= set(ACTIF_SIMPLIFIE) | set(PASSIF_SIMPLIFIE)
    assert sections["2033-B"] == set(COMPTE_RESULTAT_SIMPLIFIE)


# ---------------------------------------------------------------- correspondance avec les ratios


def fausse_liasse(regime="simplifie", valeur=10):
    mapping = MAPPING_SIMPLIFIE if regime == "simplifie" else MAPPING
    bilan = {"fichier": "bilan.pdf", "siret": "12345678900011", "date_cloture": "2023-12-31", "regime": regime,
             "actif": {}, "passif": {}, "compte_resultat": {}, "annexes": {}}
    for section, colonne, codes in mapping.values():
        for code in codes:
            bilan[section].setdefault(code, {})[colonne] = valeur
    return bilan


def test_chiffre_d_affaires_somme_des_ventes():
    # CA = ventes de marchandises (210) + production vendue biens (214) + services (218)
    assert donnees_depuis_liasse(fausse_liasse())["CA"]["value"] == 30


def test_donnees_sans_equivalent_absentes_pas_a_zero():
    # le 2033-A ne distingue pas les emprunts bancaires (156 regroupe tout) : la donnée n'est pas inventée
    data = donnees_depuis_liasse(fausse_liasse())
    assert "EMPR_ETAB" not in data
    assert calculer("R05.2", data).status is Status.MISSING   # gearing


def test_ratios_calculables_au_regime_simplifie():
    data = donnees_depuis_liasse(fausse_liasse())
    assert calculer("R02.5", data).status is Status.OK        # marge d'exploitation = RE / CA
    assert calculer("R05.1", data).status is Status.OK        # autonomie financière = CP / total passif


def test_bilan_sans_regime_lu_comme_regime_normal():
    # bilans extraits avant cette fonctionnalité (base de l'interface) : pas de clé "regime"
    bilan = fausse_liasse(regime="normal")
    del bilan["regime"]
    assert donnees_depuis_liasse(bilan)["CA"]["code"] == "FL"


@pytest.mark.parametrize("cle", sorted(MAPPING_SIMPLIFIE))
def test_chaque_donnee_simplifiee_existe_au_regime_normal(cle):
    # les ratios ne connaissent que les données du régime normal
    assert cle in MAPPING
