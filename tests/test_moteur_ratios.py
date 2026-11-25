"""Règles générales du moteur de ratios (module_ratios.calculer) : statuts, traçabilité, paramètres."""
from __future__ import annotations

import pytest

from module_ratios import RATIOS, Status, calculer, calculer_tout, ratios_demandes
from module_ratios.fields import FIELDS


def test_catalogue_complet_66_ratios():
    assert len(RATIOS) == 66


def test_chaque_ratio_a_une_priorite_et_un_sens_valides():
    for r in RATIOS.values():
        assert r.priority in ("P1", "P2", "P3"), r.id
        assert r.sense in ("up", "down", "neutral"), r.id


def test_calculer_tout_renvoie_un_resultat_par_ratio(entreprise_saine):
    resultats = calculer_tout(entreprise_saine)
    assert set(resultats) == set(RATIOS)


def test_donnee_manquante_jamais_remplacee_par_zero(entreprise_saine):
    del entreprise_saine["CA_N1"]
    r = calculer("R01.1", entreprise_saine)
    assert r.status is Status.MISSING
    assert r.value is None
    assert "CA_N1" in r.message


def test_donnee_a_none_traitee_comme_manquante(entreprise_saine):
    entreprise_saine["CA_N1"] = None
    assert calculer("R01.1", entreprise_saine).status is Status.MISSING


def test_zero_explicite_est_une_vraie_valeur(entreprise_saine):
    # une ligne vide de la liasse est transmise à 0 : le ratio est calculé normalement
    entreprise_saine["DISPO"] = 0
    r = calculer("R06.4", entreprise_saine)
    assert r.status is Status.OK
    assert r.value == 0


def test_denominateur_nul_donne_non_significatif(entreprise_saine):
    entreprise_saine["CA_N1"] = 0
    r = calculer("R01.1", entreprise_saine)
    assert r.status is Status.NOT_SIGNIFICANT
    assert r.value is None


def test_denominateur_negatif_donne_non_significatif(entreprise_saine):
    entreprise_saine["CP"] = -50_000   # ROE sur capitaux propres négatifs : trompeur
    assert calculer("R03.1", entreprise_saine).status is Status.NOT_SIGNIFICANT


def test_inputs_listent_toutes_les_donnees_sources(entreprise_saine):
    # R02.4 = EBE / CA, et l'EBE est un agrégat : on doit retrouver ses composantes
    r = calculer("R02.4", entreprise_saine)
    assert {"CA", "ACH_MP", "ACE", "SAL", "CHSOC", "IMPOTS"} <= set(r.inputs)
    assert r.inputs["CA"]["value"] == 1_000_000


def test_provenance_conservee(entreprise_saine):
    entreprise_saine["CA"] = {"value": 1_000_000, "code": "FL", "document": "bilan.pdf", "page": 3}
    r = calculer("R01.1", entreprise_saine)
    assert r.inputs["CA"] == {"value": 1_000_000, "code": "FL", "document": "bilan.pdf", "page": 3}


def test_parametre_utilise_apparait_dans_les_inputs(entreprise_saine):
    r = calculer("R07.3", entreprise_saine)   # utilise COEF_TVA et JOURS
    assert r.inputs["COEF_TVA"] == {"value": 1.2, "note": "paramètre"}


def test_parametre_surcharge(entreprise_saine):
    defaut = calculer("R07.3", entreprise_saine).value
    sans_tva = calculer("R07.3", entreprise_saine, params={"COEF_TVA": 1.0}).value
    assert sans_tva == pytest.approx(defaut * 1.2)


def test_parametre_absent_donne_manquant(entreprise_saine):
    # WACC n'a pas de valeur par défaut : le ratio de création de valeur ne peut pas être calculé
    r = calculer("R03.4", entreprise_saine)
    assert r.status is Status.MISSING
    assert "WACC" in r.message


def test_calcul_deterministe(entreprise_saine):
    a = calculer_tout(entreprise_saine)
    b = calculer_tout(entreprise_saine)
    assert {k: v.value for k, v in a.items()} == {k: v.value for k, v in b.items()}


def test_ratios_demandes_existent():
    demandes = ratios_demandes()
    assert demandes
    assert all(rid in RATIOS for rid in demandes)


def test_les_donnees_de_test_couvrent_le_dictionnaire(entreprise_saine):
    # garde-fou du jeu de test : si un champ est ajouté à FIELDS, il faut l'ajouter à conftest.py
    assert set(FIELDS) <= set(entreprise_saine)
