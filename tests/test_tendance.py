"""Trend Indicator (SCRUM-98)."""
from module_score.tendance import INDICATEURS, tendance

STABLE = {k: 100.0 for k in INDICATEURS}


def ex(exercice, score, plafonds=(), **indicateurs):
    return {"exercice": exercice, "score": score, "plafonds": list(plafonds), "indicateurs": {**STABLE, **indicateurs}}


def test_sans_exercice_precedent():
    assert tendance([ex(2023, 60)]) is None


def test_stabilite():
    t = tendance([ex(2022, 60), ex(2023, 61)])
    assert t["niveau"] == "stable" and t["signaux"] == [] and t["ruptures"] == []


def test_amelioration_forte_score_et_indicateurs():
    t = tendance([ex(2022, 50), ex(2023, 62, CA=120, EBE=130, CAF=130, FCF=130, DETTE_NETTE=50)])
    assert t["delta"] == 12.0
    assert t["solde"] == round(5 / 8, 2)
    assert t["niveau"] == "amelioration_forte"


def test_le_solde_des_indicateurs_nuance_le_score():
    # le score monte de 4 points mais 4 indicateurs sur 8 se dégradent
    t = tendance([ex(2022, 50), ex(2023, 54, CA=80, EBE=80, CAF=80, BFR_EXP=150)])
    assert t["signal"] == round((0.4 - 0.5) / 2, 2)
    assert t["niveau"] == "stable"


def test_degradation_significative():
    t = tendance([ex(2022, 70), ex(2023, 55, CA=80, EBE=50, CAF=50, FCF=50)])
    assert t["niveau"] == "degradation_forte"


def test_dette_en_baisse_est_une_amelioration():
    t = tendance([ex(2022, 60), ex(2023, 60, DETTE_NETTE=50)])
    assert t["signaux"][0]["qualite"] == "good"


def test_rupture_passage_en_negatif_et_nouveau_garde_fou():
    t = tendance([ex(2022, 60), ex(2023, 40, ["EBE négatif"], EBE=-10)])
    assert "EBE comptable devenu négatif" in t["ruptures"]
    assert "Nouveau garde-fou : EBE négatif" in t["ruptures"]


def test_forte_baisse_apres_une_annee_stable_est_une_rupture():
    t = tendance([ex(2021, 60), ex(2022, 60), ex(2023, 55, CA=70)])
    assert t["ruptures"] == ["Chiffre d'affaires : forte dégradation (-30 %)"]


def test_forte_baisse_qui_prolonge_une_baisse_n_est_pas_une_rupture():
    t = tendance([ex(2021, 60, CA=130), ex(2022, 60), ex(2023, 55, CA=70)])
    assert t["ruptures"] == []


def test_sans_score_le_solde_seul_decide():
    t = tendance([ex(2022, None), ex(2023, None, CA=50, EBE=50, CAF=50, FCF=50, TRESO_NETTE=50)])
    assert t["delta"] is None and t["niveau"] == "degradation_forte"


def test_indicateur_inconnu_hors_du_solde():
    t = tendance([ex(2022, 60), ex(2023, 60, CA=150, EBE_RETRAITE=None)])
    assert t["solde"] == round(1 / 7, 2)
