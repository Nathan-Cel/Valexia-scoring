"""Atelier AHP (SCRUM-96) : poids par vecteur propre, ratio de cohérence, échelle de Saaty, lecture du CSV."""
from __future__ import annotations

import pytest

from module_score import ahp, config


def test_matrice_coherente_redonne_les_poids():
    poids = {1: 50, 2: 30, 3: 20}
    familles, a = ahp.matrice_depuis_poids(poids, saaty=False)
    r = ahp.analyser(a, familles)
    assert r.poids == pytest.approx(poids)
    assert r.lambda_max == pytest.approx(3)
    assert r.ratio_coherence == pytest.approx(0, abs=1e-9)
    assert r.coherent


def test_exemple_classique_de_saaty():
    # matrice 3 × 3 connue : poids ≈ 63,7 / 25,8 / 10,5 et CR ≈ 0,033
    a = [[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]]
    r = ahp.analyser(a)
    assert [round(r.poids[i], 1) for i in (1, 2, 3)] == [63.7, 25.8, 10.5]
    assert r.ratio_coherence == pytest.approx(0.033, abs=0.002)


def test_matrice_incoherente_detectee():
    # A > B, B > C mais C nettement > A
    a = [[1, 5, 1 / 7], [1 / 5, 1, 5], [7, 1 / 5, 1]]
    r = ahp.analyser(a)
    assert r.ratio_coherence > ahp.SEUIL_COHERENCE
    assert not r.coherent


@pytest.mark.parametrize("matrice", [
    [[1, 2], [2, 1]],              # non réciproque
    [[2, 1], [1, 1]],              # diagonale ≠ 1
    [[1, -1], [-1, 1]],            # valeur négative
    [[1, 2, 3], [1 / 2, 1, 1]],    # pas carrée
])
def test_matrice_invalide_refusee(matrice):
    with pytest.raises(ValueError):
        ahp.analyser(matrice)


@pytest.mark.parametrize("x, attendu", [(1, 1), (2.5, 3), (2.4, 2), (12, 9), (0.45, 1 / 2), (0.4, 1 / 3), (0.2, 1 / 5)])
def test_arrondi_saaty(x, attendu):
    assert ahp.arrondir_saaty(x) == pytest.approx(attendu)


def test_poids_arrondis_font_100():
    r = ahp.analyser(*reversed(ahp.matrice_depuis_poids(config.PONDERATIONS["akbi-2026-11-25"])))
    assert sum(r.poids_arrondis().values()) == 100


def test_matrice_proposee_pour_l_atelier():
    # matrice de Saaty déduite des poids de M. Akbi : cohérente et proche des poids visés (± 1,5 point)
    familles, a = ahp.matrice_depuis_poids(config.PONDERATIONS["akbi-2026-11-25"])
    r = ahp.analyser(a, familles)
    assert r.coherent and r.ratio_coherence < 0.02
    for f, p in config.PONDERATIONS["akbi-2026-11-25"].items():
        assert r.poids[f] == pytest.approx(p, abs=1.5)


def test_lecture_du_csv(tmp_path):
    chemin = tmp_path / "atelier.csv"
    # seul le triangle supérieur compte : le reste peut être vide ou faux
    chemin.write_text("famille,5,8,4\n5,1,1,5\n8,,1,\"5\"\n4,x,,1\n", encoding="utf-8")
    familles, a = ahp.lire_csv(str(chemin))
    assert familles == [5, 8, 4]
    assert a[2][0] == pytest.approx(1 / 5)
    r = ahp.analyser(a, familles)
    assert r.poids[5] == pytest.approx(r.poids[8])
    assert r.poids[5] == pytest.approx(5 * r.poids[4])


def test_lecture_des_fractions(tmp_path):
    chemin = tmp_path / "atelier.csv"
    chemin.write_text("famille,1,2\n1,1,1/3\n2,,1\n", encoding="utf-8")
    _, a = ahp.lire_csv(str(chemin))
    assert a[0][1] == pytest.approx(1 / 3) and a[1][0] == pytest.approx(3)
