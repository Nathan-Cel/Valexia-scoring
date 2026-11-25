"""Passage de la liasse extraite aux données des ratios, et liaison avec l'exercice N-1."""
from __future__ import annotations

import pytest

from module_ratios import Status, calculer, donnees_depuis_liasse, trouver_precedent
from module_ratios.liasse import MAPPING


def fausse_liasse(siret="12345678900011", cloture="2023-12-31", valeur=10, fichier="bilan_2023.pdf") -> dict:
    """Une liasse au format de module_extraction où chaque ligne utilisée vaut `valeur`."""
    bilan = {"fichier": fichier, "siret": siret, "date_cloture": cloture,
             "actif": {}, "passif": {}, "compte_resultat": {}, "annexes": {}}
    for section, colonne, codes in MAPPING.values():
        for code in codes:
            bilan[section].setdefault(code, {})[colonne] = valeur
    return bilan


def test_une_ligne_par_donnee():
    data = donnees_depuis_liasse(fausse_liasse())
    assert data["CA"]["value"] == 10
    assert data["CA"]["code"] == "FL"
    assert data["CA"]["document"] == "bilan_2023.pdf"


def test_plusieurs_lignes_sont_sommees():
    data = donnees_depuis_liasse(fausse_liasse())
    assert data["DOT_PR"]["value"] == 30          # GB + GC + GD
    assert data["DOT_PR"]["code"] == "GB + GC + GD"


def test_colonnes_brut_amort_net_de_l_actif():
    bilan = fausse_liasse()
    bilan["actif"]["BJ"] = {"brut": 1000, "amort": 300, "net": 700}
    data = donnees_depuis_liasse(bilan)
    assert data["IMMO_BRUT"]["value"] == 1000
    assert data["AMORT"]["value"] == 300


def test_ligne_absente_donne_none_pas_zero():
    bilan = fausse_liasse()
    bilan["compte_resultat"]["GC"]["valeur"] = None   # formulaire illisible
    assert donnees_depuis_liasse(bilan)["DOT_PR"]["value"] is None


def test_sans_n1_les_ratios_d_evolution_sont_manquants():
    data = donnees_depuis_liasse(fausse_liasse())
    assert "CA_N1" not in data
    assert calculer("R01.1", data).status is Status.MISSING


def test_avec_n1_les_donnees_n1_sont_lues_sur_la_liasse_precedente():
    n = fausse_liasse(valeur=20)
    n1 = fausse_liasse(cloture="2022-12-31", valeur=10, fichier="bilan_2022.pdf")
    data = donnees_depuis_liasse(n, precedent=n1)
    assert data["CA_N1"]["value"] == 10
    assert data["CA_N1"]["document"] == "bilan_2022.pdf"
    assert calculer("R01.1", data).value == pytest.approx(1.0)   # 20 contre 10 : +100 %


def test_ebe_n1_recalcule_sur_la_liasse_precedente():
    n1 = fausse_liasse(cloture="2022-12-31", valeur=10)
    data = donnees_depuis_liasse(fausse_liasse(), precedent=n1)
    # l'EBE n'est pas une ligne de la liasse : il est recalculé, et la provenance le dit
    assert data["EBE_N1"]["note"] == "calculé sur la liasse N-1"
    assert data["EBE_N1"]["value"] is not None


def test_mauvais_siret_refuse():
    n1 = fausse_liasse(siret="99999999900099", cloture="2022-12-31")
    with pytest.raises(ValueError):
        donnees_depuis_liasse(fausse_liasse(), precedent=n1)


def test_mauvaise_annee_refusee():
    n1 = fausse_liasse(cloture="2021-12-31")
    with pytest.raises(ValueError):
        donnees_depuis_liasse(fausse_liasse(), precedent=n1)


def test_trouver_precedent():
    n = fausse_liasse()
    n1 = fausse_liasse(cloture="2022-12-31")
    autre = fausse_liasse(siret="99999999900099", cloture="2022-12-31")
    assert trouver_precedent(n, [autre, n, n1]) is n1
    assert trouver_precedent(n1, [n, n1, autre]) is None


def test_trouver_precedent_sans_date_de_cloture():
    n = fausse_liasse(cloture=None)
    assert trouver_precedent(n, [fausse_liasse(cloture="2022-12-31")]) is None
