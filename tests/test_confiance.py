"""Tests du Confidence Score (module_score/confiance.py) : une liasse fictive aux montants ronds."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from module_score.confiance import (  # noqa: E402
    POIDS, actualite, controles_comptables, evaluer_confiance, fiabilite_extraction, niveau,
)

AUJOURD_HUI = date(2026, 11, 25)


def liasse(**surcharges):
    """Liasse cohérente : bilan équilibré à 1 000, résultat 100, CA 900 = 400 + 0 + 500."""
    bilan = {
        "date_cloture": "2025-12-31", "duree_mois": 12,
        "actif": {"CO": {"net": 1000}},
        "passif": {"EE": {"valeur": 1000}, "DI": {"valeur": 100}, "DL": {"valeur": 400}},
        "compte_resultat": {"FC": {"valeur": 400}, "FF": {"valeur": 0}, "FI": {"valeur": 500},
                            "FL": {"valeur": 900}, "HN": {"valeur": 100}},
    }
    for chemin, valeur in surcharges.items():
        section, code, colonne = chemin.split("__")
        bilan[section][code][colonne] = valeur
    return bilan


def donnees(**surcharges):
    d = {
        "CA": {"value": 900, "code": "FL"},
        "RN": {"value": 100, "code": "HN"},
        "CP": {"value": 400, "code": "DL"},
        "EBE_N1": {"value": 50, "code": "VA + ...", "note": "calculé sur la liasse N-1"},
        "TAUX_IS": {"value": 0.25},  # paramètre : ni code ni note, hors fiabilité
    }
    d.update(surcharges)
    return d


# ------------------------------------------------------------------ contrôles comptables
def test_liasse_coherente_passe_tous_les_controles():
    assert [c.statut for c in controles_comptables(liasse())] == ["ok", "ok", "ok"]


def test_bilan_desequilibre_est_un_echec_bloquant():
    c = controles_comptables(liasse(passif__EE__valeur=990))[0]
    assert (c.id, c.statut, c.bloquant) == ("bilan_equilibre", "echec", True)
    assert "écart 10 €" in c.detail


def test_ecart_d_arrondi_tolere():
    assert controles_comptables(liasse(passif__EE__valeur=1001))[0].statut == "ok"


def test_resultat_different_entre_bilan_et_compte_de_resultat():
    c = controles_comptables(liasse(compte_resultat__HN__valeur=90))[1]
    assert (c.id, c.statut, c.bloquant) == ("resultat", "echec", False)


def test_donnee_non_lue_rend_le_controle_non_verifiable():
    assert controles_comptables(liasse(compte_resultat__FF__valeur=None))[2].statut == "non_verifiable"


# ------------------------------------------------------------------ fiabilité de l'extraction
def test_fiabilite_parfaite_quand_tout_est_lu():
    assert fiabilite_extraction(donnees())[0] == 1.0


def test_saisie_manuelle_et_donnee_absente_baissent_la_fiabilite():
    d = donnees(CA={"value": 900, "code": None, "note": "Saisi à la main"}, RN={"value": None, "code": "HN"})
    score, remarques = fiabilite_extraction(d)
    assert score == pytest.approx(2 / 4)  # CA, RN, CP, EBE_N1 : 2 lues sur 4
    assert len(remarques) == 2


# ------------------------------------------------------------------ actualité
def test_actualite_maximale():
    assert actualite(3, 12, "2025-12-31", AUJOURD_HUI)[0] == 1.0


def test_un_seul_exercice_de_6_mois():
    score, remarques = actualite(1, 6, "2025-12-31", AUJOURD_HUI)
    assert score == pytest.approx(0.5 / 3 + 0.125 + 0.25)
    assert any("6 mois" in r for r in remarques)


def test_comptes_anciens_penalises():
    # clôture il y a 30 mois : 12 mois au-delà du seuil de 18 -> récence 0
    assert actualite(3, 12, "2024-05-31", AUJOURD_HUI)[0] == pytest.approx(0.75)


# ------------------------------------------------------------------ niveaux et score global
@pytest.mark.parametrize("score, attendu", [(0.95, "elevee"), (0.90, "elevee"), (0.80, "satisfaisante"),
                                             (0.75, "satisfaisante"), (0.65, "indicative"), (0.59, "insuffisante")])
def test_paliers(score, attendu):
    assert niveau(score)[0] == attendu


def test_poids_proposes_par_m_akbi():
    assert POIDS == {"completude": 35, "fiabilite": 25, "coherence": 25, "actualite": 15}


def test_score_global_pondere():
    c = evaluer_confiance(0.8, donnees(), liasse(), 3, AUJOURD_HUI)
    assert c.dimensions == {"completude": 0.8, "fiabilite": 1.0, "coherence": 1.0, "actualite": 1.0}
    assert c.score == pytest.approx((35 * 0.8 + 25 + 25 + 15) / 100)
    assert c.niveau == "elevee" and c.bloquants == []


def test_donnee_critique_manquante_bloque_la_recommandation():
    c = evaluer_confiance(1.0, donnees(CP={"value": None, "code": "DL"}), liasse(), 3, AUJOURD_HUI)
    assert c.bloquants == ["Donnée critique manquante : capitaux propres."]


def test_bilan_desequilibre_bloque_la_recommandation():
    c = evaluer_confiance(1.0, donnees(), liasse(passif__EE__valeur=900), 3, AUJOURD_HUI)
    assert len(c.bloquants) == 1 and "Bilan équilibré" in c.bloquants[0]
    assert c.dimensions["coherence"] == pytest.approx(2 / 3, abs=1e-3)  # arrondi à 3 décimales


# ------------------------------------------------------------------ contrôles de module_controles (SCRUM-92)
def test_controles_de_module_controles_remplacent_les_controles_de_base():
    from module_ratios.model import CheckResult
    from module_score.confiance import controles_depuis
    externes = controles_depuis([
        CheckResult("actif_passif", "Total actif = total passif", True, "ok", "error"),
        CheckResult("capitaux_n1", "Variation des capitaux propres", False, "écart 500 €", "warning"),
        CheckResult("report_n1", "Report à nouveau N-1", None, "2058-C absent", "warning"),
    ])
    c = evaluer_confiance(1.0, donnees(), liasse(passif__EE__valeur=900), 3, AUJOURD_HUI, controles=externes)
    assert [x.id for x in c.controles] == ["actif_passif", "capitaux_n1", "report_n1"]
    assert c.dimensions["coherence"] == pytest.approx(0.5)   # 1 réussi sur 2 vérifiables
    assert c.bloquants == []                                 # un « warning » ne bloque pas


def test_controle_externe_de_niveau_error_en_echec_bloque():
    from module_ratios.model import CheckResult
    from module_score.confiance import controles_depuis
    externes = controles_depuis([CheckResult("actif_passif", "Total actif = total passif", False, "écart 10 €", "error")])
    c = evaluer_confiance(1.0, donnees(), liasse(), 3, AUJOURD_HUI, controles=externes)
    assert c.bloquants == ["Total actif = total passif : écart 10 €"]
