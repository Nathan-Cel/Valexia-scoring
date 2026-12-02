"""Versions des pondérations (SCRUM-96) : rejeu avec une ancienne version, comparaison, AHP."""
import pytest

from module_ratios import calculer_tout
from module_score import calculer_score, config
from module_score.ahp import ahp
from module_score.comparer import comparer


@pytest.mark.parametrize("version", config.POIDS_FAMILLES)
def test_chaque_version_pese_100_sur_les_9_familles(version):
    poids = config.POIDS_FAMILLES[version]
    assert sum(poids.values()) == 100
    assert set(poids) == set(config.NOMS_FAMILLES)


def test_la_version_par_defaut_existe():
    assert config.VERSION in config.POIDS_FAMILLES


def test_rejeu_avec_une_ancienne_version(entreprise_saine):
    resultats = calculer_tout(entreprise_saine)
    ancien = calculer_score(resultats, "0.1.0")
    assert ancien.version == "0.1.0"
    assert [f.poids for f in ancien.familles] == list(config.POIDS_FAMILLES["0.1.0"].values())


def test_comparer_deux_versions(entreprise_saine):
    resultats = calculer_tout(entreprise_saine)
    c = comparer(resultats, "0.1.0", "0.2.0")
    assert c["a"][0] == calculer_score(resultats, "0.1.0").score
    assert c["b"][0] == calculer_score(resultats, "0.2.0").score
    assert c["ecart"] == round(c["b"][0] - c["a"][0], 1)


def test_ahp_matrice_coherente():
    # poids 4/2/1 : la matrice des rapports est parfaitement cohérente
    poids, cr = ahp([[1, 2, 4], [1 / 2, 1, 2], [1 / 4, 1 / 2, 1]])
    assert poids == pytest.approx([4 / 7, 2 / 7, 1 / 7])
    assert cr == pytest.approx(0, abs=1e-9)


def test_ahp_matrice_incoherente():
    # A > B, B > C mais C > A : incohérent
    _, cr = ahp([[1, 3, 1 / 3], [1 / 3, 1, 3], [3, 1 / 3, 1]])
    assert cr > 0.10


def test_matrice_d_atelier_lue_depuis_le_csv():
    from pathlib import Path

    from module_score.ahp import lire_csv
    chemin = Path(__file__).resolve().parent.parent / "documentation" / "atelier_ahp.csv"
    familles, matrice = lire_csv(str(chemin))
    assert familles == list(config.NOMS_FAMILLES)
    assert matrice[8][0] == pytest.approx(1 / 5)     # Point mort / Solvabilité, déduit du triangle supérieur
    poids, cr = ahp(matrice)
    assert cr < 0.01
    for f, p in zip(familles, poids):
        assert 100 * p == pytest.approx(config.POIDS_FAMILLES["0.2.0"][f], abs=1.5)


def test_csv_d_atelier_invalide(tmp_path):
    from module_score.ahp import lire_csv
    chemin = tmp_path / "m.csv"
    chemin.write_text("famille,1,2\n2,1,3\n1,,1\n", encoding="utf-8")   # ordre différent en ligne
    with pytest.raises(ValueError):
        lire_csv(str(chemin))
