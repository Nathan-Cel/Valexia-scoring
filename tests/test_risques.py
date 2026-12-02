"""Risk Engine (SCRUM-99)."""
from module_risques import detecter

SAIN = {"CA": 1_000_000, "EBE": 150_000, "CAF": 120_000, "RN": 60_000, "DETTE_NETTE": 100_000,
        "R05.1": 0.4, "R05.4": 0.7, "R05.9": 3.0, "R06.2": 1.8, "R07.2": 40, "R07.3": 45, "R10.3": 80_000}


def ex(exercice, **valeurs):
    return {"exercice": exercice, "valeurs": {**SAIN, **valeurs}}


def codes(alertes):
    return [a.code for a in alertes]


def test_entreprise_saine_sans_alerte():
    assert detecter([ex(2021), ex(2022), ex(2023)]) == []
    assert detecter([]) == []


def test_alertes_classees_de_la_plus_grave_a_la_moins_grave():
    a = detecter([ex(2023, RN=-10_000, EBE=-5_000, **{"R05.1": -0.1})])
    assert [x.niveau for x in a] == ["critical", "major", "warning"]
    assert codes(a) == ["cp_negatifs", "ebe_negatif", "resultat_negatif"]


def test_chaque_alerte_dit_ce_qui_l_a_declenchee():
    (a,) = detecter([ex(2023, **{"R10.3": -50_000, "R06.2": 0.8})])
    assert a.code == "tresorerie_crise" and a.niveau == "critical"
    assert a.donnees == [{"cle": "R10.3", "exercice": 2023, "valeur": -50_000},
                         {"cle": "R06.2", "exercice": 2023, "valeur": 0.8}]
    assert a.explication.startswith("2023 : ") and a.verification


def test_risque_recent_jamais_compense_par_l_historique():
    a = detecter([ex(2021, CA=5_000_000), ex(2022, CA=5_000_000), ex(2023, **{"R05.9": 0.3})])
    assert codes(a) == ["cp_moitie_capital"]


def test_donnee_manquante_pas_d_alerte():
    assert detecter([ex(2023, EBE=None)]) == []


def test_ca_en_baisse_continue():
    a = detecter([ex(2021, CA=1_000_000), ex(2022, CA=900_000), ex(2023, CA=800_000)])
    assert codes(a) == ["ca_baisse_continue"] and a[0].niveau == "major"
    assert "(-20 %)" in a[0].explication
    assert detecter([ex(2022, CA=900_000), ex(2023, CA=800_000)]) == []   # 2 exercices : pas une tendance


def test_ebe_negatif_recurrent_remplace_l_alerte_annuelle():
    a = detecter([ex(2021, EBE=-1), ex(2022, EBE=10), ex(2023, EBE=-2)])
    assert codes(a) == ["ebe_negatif_recurrent"] and a[0].niveau == "critical"


def test_ebe_redevenu_positif_n_est_pas_recurrent():
    assert detecter([ex(2021, EBE=-1), ex(2022, EBE=-1), ex(2023)]) == []


def test_dette_en_hausse_continue():
    a = detecter([ex(2021, DETTE_NETTE=100), ex(2022, DETTE_NETTE=200), ex(2023, DETTE_NETTE=300)])
    assert codes(a) == ["dette_hausse_continue"]


def test_bfr_et_creances_en_degradation():
    a = detecter([ex(2022), ex(2023, **{"R07.2": 60, "R07.3": 70})])
    assert codes(a) == ["bfr_degradation", "creances_hausse"]


def test_delai_clients_eleve():
    assert codes(detecter([ex(2023, **{"R07.3": 120})])) == ["delai_clients"]


def test_seuls_les_3_derniers_exercices():
    a = detecter([ex(2019, EBE=-1), ex(2020, CA=2_000_000), ex(2021, CA=1_500_000), ex(2022), ex(2023, EBE=-1)])
    assert codes(a) == ["ebe_negatif"]
