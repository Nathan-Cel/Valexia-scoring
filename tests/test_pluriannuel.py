"""Score global sur les 3 derniers exercices (SCRUM-95)."""
from module_score.pluriannuel import score_global


def test_moyenne_50_30_20_et_variante_60_30_10():
    g = score_global([(2021, 40, False), (2022, 60, False), (2023, 80, False)])
    assert g.moyenne == 0.2 * 40 + 0.3 * 60 + 0.5 * 80 == 66.0
    assert g.moyenne_variante == 0.1 * 40 + 0.3 * 60 + 0.6 * 80 == 70.0
    assert (g.score, g.classe, g.regle) == (66.0, "B", None)
    assert g.poids == [0.2, 0.3, 0.5]


def test_seuls_les_3_derniers_exercices_comptent():
    g = score_global([(2020, 0, False), (2021, 40, False), (2022, 60, False), (2023, 80, False)])
    assert g.exercices == [2021, 2022, 2023]


def test_exercice_manquant_au_milieu_garde_les_poids_par_anciennete():
    g = score_global([(2021, 40, False), (2023, 80, False)])
    assert g.poids == [round(20 / 70, 3), round(50 / 70, 3)]
    assert g.score == round((20 * 40 + 50 * 80) / 70, 1)


def test_un_seul_exercice():
    g = score_global([(2023, 55, False)])
    assert (g.score, g.exercices, g.poids) == (55.0, [2023], [1.0])


def test_degradation_recente_non_masquee_par_la_moyenne():
    g = score_global([(2021, 90, False), (2022, 90, False), (2023, 60, False)])
    assert g.moyenne == 75.0
    assert g.score == 60.0 and g.classe == "C"
    assert "baisse de 30,0 pts" in g.regle


def test_garde_fou_recent_non_compense_par_l_historique():
    g = score_global([(2021, 80, False), (2022, 80, False), (2023, 40, True)])
    assert g.score == 40.0
    assert "garde-fou" in g.regle


def test_moyenne_deja_sous_le_dernier_score_n_est_pas_corrigee():
    # le dernier exercice baisse mais reste au-dessus de la moyenne tirée par un exercice ancien très faible
    g = score_global([(2021, 10, False), (2022, 80, False), (2023, 70, False)])
    assert g.score == g.moyenne and g.regle is None


def test_dernier_exercice_sans_score():
    assert score_global([(2022, 60, False), (2023, None, False)]) is None
    assert score_global([]) is None
