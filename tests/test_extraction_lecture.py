"""Lecture des nombres de la liasse (module_extraction), sans PDF : on simule les mots renvoyés par pdftotext.

Un mot est (x_min, y_centre, x_max, texte), comme dans read_pages.
"""
from __future__ import annotations

import pytest

from module_extraction.extract import closing_date, first_value, numbers_after, parse_number

CODES = {"FL", "FM"}


def ligne(*mots, y=100.0):
    """Place les mots de gauche à droite sur une même ligne : (x_min, texte) -> mot complet."""
    return [(x, y, x + 3 * len(t), t) for x, t in mots]


@pytest.mark.parametrize("texte, attendu", [("1234", 1234), ("0", 0), ("4,00", 4.0), ("12,5", 12.5)])
def test_parse_number(texte, attendu):
    assert parse_number(texte) == attendu


def test_nombre_simple():
    assert numbers_after(ligne((10, "FL"), (50, "1234")), "FL", CODES) == [(62, 1234)]


def test_milliers_separes_par_un_espace():
    # « 1 347 936 » est découpé en trois mots proches
    mots = ligne((10, "FL"), (50, "1"), (55, "347"), (66, "936"))
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [1_347_936]


def test_deux_colonnes_bien_separees():
    mots = ligne((10, "FL"), (50, "100"), (120, "200"))
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [100, 200]


def test_negatif_entre_parentheses():
    mots = ligne((10, "FL"), (50, "(1"), (58, "500)"))
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [-1500]


def test_signe_moins_isole():
    mots = ligne((10, "FL"), (50, "-"), (54, "250"))
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [-250]


def test_s_arrete_au_code_suivant():
    mots = ligne((10, "FL"), (50, "100"), (90, "FM"), (130, "999"))
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [100]


def test_ignore_les_mots_d_une_autre_ligne():
    mots = ligne((10, "FL"), (50, "100")) + ligne((50, "777"), y=130.0)
    assert [v for _, v in numbers_after(mots, "FL", CODES)] == [100]


def test_case_vide_vaut_zero():
    assert first_value(ligne((10, "FL")), "FL", CODES) == 0


def test_code_absent_vaut_none():
    # code introuvable (formulaire manquant) : None, pour ne pas confondre avec un vrai 0
    assert first_value(ligne((10, "FM"), (50, "5")), "FL", CODES) is None


def test_date_de_cloture_juste_apres_son_libelle():
    mots = [(500, 170, 510, "clos"), (512, 170, 520, "le"), (500, 184, 545, "30/09/2023")]
    assert closing_date(mots) == "30/09/2023"


def test_date_de_cloture_hors_ordre_de_lecture():
    # pdftotext peut placer la date (dans sa propre case, sous le libellé) plus loin dans le texte
    mots = [(500, 170, 510, "clos"), (512, 170, 520, "le"), (300, 190, 320, "Brut"),
            (20, 700, 65, "2021-09-30"), (500, 184, 545, "2023-09-30")]
    assert closing_date(mots) == "2023-09-30"


def test_date_de_cloture_absente():
    assert closing_date([(500, 170, 510, "clos"), (512, 170, 520, "le")]) is None
    assert closing_date([(500, 184, 545, "2023-09-30")]) is None
