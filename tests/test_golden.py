"""Golden Dataset synthétique et analyse de sensibilité (SCRUM-101) : le moteur réagit comme un analyste l'attend."""
import pytest

from benchmark.golden import PROFILS, analyser
from benchmark.sensibilite import analyser as sensibilite
from module_ratios import calculer_tout
from module_score import config

R = {nom: analyser(series) for nom, series in PROFILS.items()}


def graves(r):
    return {c for c, n in r["alertes"].items() if n in ("critical", "major")}


def test_saine():
    assert R["saine"]["classe"] in ("A", "B") and graves(R["saine"]) == set()


def test_croissance():
    assert R["croissance"]["tendance"].startswith("amelioration") and graves(R["croissance"]) == set()


def test_endettee():
    assert "dette_ebe" in R["endettee"]["alertes"]
    assert R["endettee"]["global"].score <= 50          # garde-fou « dette > 6 ans d'EBE »


def test_tension_tresorerie():
    assert R["tension_tresorerie"]["alertes"]["tresorerie_crise"] == "critical"
    assert R["tension_tresorerie"]["tendance"].startswith("degradation")


def test_degradation_non_masquee_par_l_historique():
    r = R["degradation"]
    assert {"ebe_negatif", "ca_baisse_continue"} <= graves(r)
    assert r["global"].regle is not None and r["global"].score == r["scores"][-1]


def test_redressement():
    r = R["redressement"]
    assert r["tendance"] == "amelioration_forte"
    assert "ebe_negatif_recurrent" not in r["alertes"]
    assert r["global"].score < r["scores"][-1]          # l'historique difficile tempère le score global


def test_donnees_incompletes():
    r = R["incomplete"]
    assert r["completude"] < config.SEUIL_CONFIANCE and r["tendance"] is None


def test_reproductible():
    assert analyser(PROFILS["degradation"]) == analyser(PROFILS["degradation"])


def test_sensibilite_restaure_les_parametres():
    poids, bornes = dict(config.POIDS_FAMILLES[config.VERSION]), config.BORNES
    lignes = sensibilite({nom: calculer_tout(serie[-1]) for nom, serie in PROFILS.items()})
    assert config.POIDS_FAMILLES[config.VERSION] == poids and config.BORNES is bornes
    assert len(lignes) == 2 * len(config.NOMS_FAMILLES) + 4
    assert all(l["ecart_max"] >= l["ecart_moyen"] >= 0 for l in lignes)
