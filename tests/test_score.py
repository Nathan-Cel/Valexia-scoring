"""VALEXIA score : notation des ratios, familles, plafonds, classes, confiance et recommandation."""
from __future__ import annotations

from dataclasses import replace

import pytest

from module_ratios import RATIOS, RatioResult, Status, Unit, calculer_tout
from module_score import calculer_score, config, noter_ratio


def resultat(rid: str, valeur: float | None, statut: Status = Status.OK) -> RatioResult:
    return RatioResult(rid, RATIOS[rid].name, statut, valeur, Unit.PCT, "1.0.0", "", {})


def tous_manquants() -> dict[str, RatioResult]:
    """Les 66 ratios à « missing » : on renseigne ensuite seulement ceux utiles au test."""
    return {rid: resultat(rid, None, Status.MISSING) for rid in RATIOS}


# ---------------------------------------------------------------- cohérence du paramétrage


def test_poids_des_familles_font_100():
    assert sum(poids for _, poids in config.FAMILLES.values()) == 100
    for nom, poids in config.PONDERATIONS.items():
        assert sum(poids.values()) == 100, nom
        assert set(poids) == set(config.NOMS_FAMILLES), nom


def test_ponderation_akbi_du_25_11():
    # SCRUM-96 : Solvabilité 20, Rentabilité 12, Cash 20, Marges 10, Trésorerie 10, Liquidité 8, BFR 8,
    # Croissance 8, Point mort 4
    assert config.PONDERATION_ACTIVE == "akbi-2026-11-25"
    assert {nom: p for nom, p in config.FAMILLES.values()} == {
        "Solvabilité & endettement": 20, "Rentabilité": 12, "Cash & investissements": 20, "Marges": 10,
        "Trésorerie": 10, "Liquidité": 8, "BFR": 8, "Croissance & activité": 8, "Point mort": 4}


def test_bornes_portent_sur_des_ratios_existants():
    assert set(config.BORNES) <= set(RATIOS)
    assert set(config.NOTE_SI_NON_SIGNIFICATIF) <= set(config.BORNES)


def test_plafonds_portent_sur_des_ratios_notes():
    for p in config.PLAFONDS:
        for rid, op, _ in p["conditions"]:
            assert rid in RATIOS, p["regle"]
            assert op in ("<", "<=", ">", ">=")


def test_classes_du_meilleur_au_moins_bon():
    minimums = [m for m, _, _ in config.CLASSES]
    assert minimums == sorted(minimums, reverse=True)
    assert minimums[-1] == 0


# ---------------------------------------------------------------- note d'un ratio


def test_note_lineaire_entre_les_bornes():
    # R01.1 : 0 à −10 %, 100 à +10 % -> 0 % donne 50
    assert noter_ratio("R01.1", resultat("R01.1", 0.0)) == (pytest.approx(50), "notée")
    assert noter_ratio("R01.1", resultat("R01.1", 0.05))[0] == pytest.approx(75)


def test_note_bornee_entre_0_et_100():
    assert noter_ratio("R01.1", resultat("R01.1", 0.50))[0] == 100
    assert noter_ratio("R01.1", resultat("R01.1", -0.50))[0] == 0


def test_note_plus_bas_est_mieux():
    # R05.4 dette nette / EBE : 0 à 5 ans, 100 à 0 an -> 1 an donne 80
    assert noter_ratio("R05.4", resultat("R05.4", 1.0))[0] == pytest.approx(80)


def test_note_au_signe():
    assert noter_ratio("R08.1", resultat("R08.1", 1.0))[0] == 100
    assert noter_ratio("R08.1", resultat("R08.1", -1.0))[0] == 0
    assert noter_ratio("R08.1", resultat("R08.1", 0.0))[0] == 0


def test_ratio_hors_score():
    assert "R01.4" not in config.BORNES
    assert noter_ratio("R01.4", resultat("R01.4", 1.0)) == (None, "hors score")


def test_ratio_manquant_jamais_note_zero():
    assert noter_ratio("R01.1", resultat("R01.1", None, Status.MISSING)) == (None, "manquant")


def test_non_significatif_avec_note_imposee():
    # pas d'intérêts : couverture des intérêts favorable
    assert noter_ratio("R05.6", resultat("R05.6", None, Status.NOT_SIGNIFICANT)) == \
        (100.0, "non significatif (note imposée)")
    # EBE négatif : dette nette / EBE défavorable
    assert noter_ratio("R05.4", resultat("R05.4", None, Status.NOT_SIGNIFICANT))[0] == 0.0


def test_non_significatif_sans_note_imposee_est_ecarte():
    assert "R01.1" not in config.NOTE_SI_NON_SIGNIFICATIF
    assert noter_ratio("R01.1", resultat("R01.1", None, Status.NOT_SIGNIFICANT)) == (None, "non significatif")


# ---------------------------------------------------------------- familles et score


def famille(s, numero):
    return next(f for f in s.familles if f.numero == numero)


def test_note_de_famille_ponderee_par_la_priorite():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", 0.40)   # P1, note 100
    res["R05.3"] = resultat("R05.3", 1.5)    # P2, note 0
    s = calculer_score(res)
    # (3 × 100 + 2 × 0) / (3 + 2) = 60
    assert famille(s, 5).note == pytest.approx(60)


def test_famille_sans_ratio_p1_non_notee():
    res = tous_manquants()
    res["R05.3"] = resultat("R05.3", 0.0)    # P2 seul
    assert famille(calculer_score(res), 5).note is None


def test_score_moyenne_des_familles_ponderee():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", 0.40)   # famille 5 (poids 20) : 100
    res["R06.2"] = resultat("R06.2", 0.8)    # famille 6 (poids 8) : 0
    s = calculer_score(res)
    # (20 × 100 + 8 × 0) / 28
    assert s.score == pytest.approx(71.4)
    assert s.classe == "B"


def test_score_avec_une_autre_ponderation():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", 0.40)   # famille 5 : 100
    res["R06.2"] = resultat("R06.2", 0.8)    # famille 6 : 0
    # anciens poids 0.1.0 : (20 × 100 + 10 × 0) / 30
    s = calculer_score(res, "equipe-0.1.0")
    assert s.score == pytest.approx(66.7)
    assert s.ponderation == "equipe-0.1.0"
    # poids libres {famille: poids}
    poids = {**config.PONDERATIONS["equipe-0.1.0"], 6: 20}
    s = calculer_score(res, poids)
    assert s.score == pytest.approx(50.0)
    assert s.ponderation == "personnalisée"
    assert famille(s, 6).poids == 20


def test_ponderation_incomplete_refusee():
    with pytest.raises(ValueError):
        calculer_score(tous_manquants(), {5: 100})


def test_ponderation_active_par_defaut():
    s = calculer_score(tous_manquants())
    assert s.ponderation == config.PONDERATION_ACTIVE
    assert [f.poids for f in s.familles] == [p for _, p in config.FAMILLES.values()]


def test_aucune_donnee_aucun_score():
    s = calculer_score(tous_manquants())
    assert s.score is None
    assert s.classe is None
    assert s.confiance == 0
    assert s.recommandation == "Score impossible : données insuffisantes"


def test_score_complet_de_l_entreprise_saine(entreprise_saine):
    s = calculer_score(calculer_tout(entreprise_saine))
    assert 0 <= s.score <= 100
    assert s.plafonds_appliques == []
    assert s.confiance > config.SEUIL_CONFIANCE
    assert not s.indicatif
    assert s.note_prix is None                       # pas de prix saisi


def test_confiance_baisse_quand_des_donnees_manquent(entreprise_saine):
    complet = calculer_score(calculer_tout(entreprise_saine)).confiance
    for k in ("CA_N1", "EBE_N1", "RN_N1", "CP_N1"):
        del entreprise_saine[k]
    assert calculer_score(calculer_tout(entreprise_saine)).confiance < complet


# ---------------------------------------------------------------- plafonds (garde-fous)


def test_plafond_capitaux_propres_negatifs():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", -0.10)
    res["R06.2"] = resultat("R06.2", 2.0)    # liquidité excellente : score brut élevé
    s = calculer_score(res)
    assert s.score <= 20
    assert "Capitaux propres négatifs" in s.plafonds_appliques
    assert s.score_avant_plafond > s.score


def test_plafond_le_plus_bas_s_applique():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", -0.10)  # plafond 20
    res["R02.4"] = resultat("R02.4", -0.05)  # plafond 40
    s = calculer_score(res)
    assert len(s.plafonds_appliques) == 2
    assert s.score <= 20


def test_plafond_a_deux_conditions_exige_les_deux():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", 0.40)
    res["R10.3"] = resultat("R10.3", -1000)  # trésorerie nette négative...
    res["R06.2"] = resultat("R06.2", 1.5)    # ... mais liquidité ≥ 1 : pas de plafond
    assert calculer_score(res).plafonds_appliques == []
    res["R06.2"] = resultat("R06.2", 0.9)
    assert "Trésorerie nette négative et liquidité générale < 1" in calculer_score(res).plafonds_appliques


def test_ratio_non_calcule_ne_declenche_pas_de_plafond():
    res = tous_manquants()
    res["R05.1"] = resultat("R05.1", None, Status.MISSING)
    res["R06.2"] = resultat("R06.2", 2.0)
    assert calculer_score(res).plafonds_appliques == []


# ---------------------------------------------------------------- classes et recommandation


@pytest.mark.parametrize("note_r06_2, classe", [
    (2.0, "A"),     # note 100
    (1.6, "B"),     # (1,6 − 0,8) / 1,2 = 66,7
    (1.4, "C"),     # 50
    (1.25, "D"),    # 37,5
    (0.8, "E"),     # 0
])
def test_classes(note_r06_2, classe):
    res = tous_manquants()
    res["R06.2"] = resultat("R06.2", note_r06_2)
    assert calculer_score(res).classe == classe


def test_classe_a_la_limite_exacte():
    res = tous_manquants()
    res["R01.1"] = resultat("R01.1", 0.0)   # note 50 exactement : classe C, pas D
    assert calculer_score(res).classe == "C"


def test_classe_coherente_avec_le_score_affiche():
    # bug trouvé par les tests : (1,4 − 0,8) / 1,2 × 100 = 49,999999… en Python,
    # affiché 50,0 mais classé D. La classe doit suivre le score affiché.
    res = tous_manquants()
    res["R06.2"] = resultat("R06.2", 1.4)
    s = calculer_score(res)
    assert s.score == 50.0
    assert s.classe == "C"


def test_recommandation_defavorable_si_classe_d_ou_e():
    res = tous_manquants()
    res["R06.2"] = resultat("R06.2", 0.8)
    assert calculer_score(res).recommandation.startswith("Défavorable")


def test_entreprise_saine_classee_a(entreprise_saine):
    # référence pour les tests de recommandation ci-dessous (score 91,3 avec la configuration actuelle)
    assert calculer_score(calculer_tout(entreprise_saine)).classe == "A"


def test_recommandation_sans_prix(entreprise_saine):
    s = calculer_score(calculer_tout(entreprise_saine))
    assert s.recommandation == "Favorable, sous réserve du prix"


def test_prix_trop_eleve_a_negocier(entreprise_saine):
    res = calculer_tout(entreprise_saine, params={"PRIX": 10_000_000})   # 50 fois l'EBE
    s = calculer_score(res)
    assert s.note_prix < config.SEUIL_PRIX
    assert s.recommandation == "À négocier : prix élevé"


def test_prix_raisonnable(entreprise_saine):
    res = calculer_tout(entreprise_saine, params={"PRIX": 600_000})      # 3 fois l'EBE
    s = calculer_score(res)
    assert s.note_prix >= config.SEUIL_PRIX
    assert s.recommandation == "Favorable"


def test_score_indicatif_signale_dans_la_recommandation():
    res = tous_manquants()
    res["R06.2"] = resultat("R06.2", 2.0)    # un seul ratio : confiance très faible
    s = calculer_score(res)
    assert s.indicatif
    assert "indicatif" in s.recommandation


def test_prix_hors_score_de_sante(entreprise_saine):
    sans_prix = calculer_score(calculer_tout(entreprise_saine)).score
    avec_prix = calculer_score(calculer_tout(entreprise_saine, params={"PRIX": 10_000_000})).score
    assert sans_prix == avec_prix
