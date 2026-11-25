"""Contrôles comptables (SCRUM-92) sur une petite liasse cohérente construite à la main.

Principe : la liasse de départ passe tous les contrôles ; on fausse une ligne et le bon contrôle doit échouer.
"""
from __future__ import annotations

import copy

import pytest

from module_controles import controler, controler_ensemble
from module_extraction.extract import ACTIF, ANNEXES, COMPTE_RESULTAT, COMPTE_RESULTAT_SUITE, PASSIF

# Exercice 2023, cohérent :
#   actif : AR 100 − 40 = 60 ; BX 50 ; CF 30 -> immobilisé 60, circulant 80, total 140 net (180 brut)
#   passif : capital 20 + réserves 25 + résultat 30 = 75 ; emprunt 35 + fournisseurs 30 = 65 ; total 140
#   résultat : CA 200 − charges 160 = 40 ; financier −5 ; impôt 5 -> 30
#   2058-C : résultat 2022 (25) entièrement mis en réserve
ACTIF_2023 = {"AR": (100, 40, 60), "BJ": (100, 40, 60), "BX": (50, 0, 50), "CF": (30, 0, 30), "CJ": (80, 0, 80),
              "CO": (180, 40, 140)}
PASSIF_2023 = {"DA": 20, "DG": 25, "DI": 30, "DL": 75, "DU": 35, "DX": 30, "EC": 65, "EE": 140}
CR_2023 = {"FI": 200, "FL": 200, "FR": 200, "FU": 100, "FY": 50, "GA": 10, "GF": 160, "GG": 40, "GR": 5, "GU": 5,
           "GV": -5, "GW": 35, "HK": 5, "HN": 30, "HL": 200, "HM": 170}
ANNEXES_2023 = {"ØD": 25, "ØF": 25, "ZD": 25, "ZH": 25}

# Exercice 2022 : résultat 25, pas de réserves ; CA 150 ; total 100
ACTIF_2022 = {"AR": (100, 20, 80), "BJ": (100, 20, 80), "CF": (20, 0, 20), "CJ": (20, 0, 20), "CO": (120, 20, 100)}
PASSIF_2022 = {"DA": 20, "DI": 25, "DL": 45, "DX": 55, "EC": 55, "EE": 100}
CR_2022 = {"FI": 150, "FL": 150, "FR": 150, "FU": 125, "GF": 125, "GG": 25, "GW": 25, "HN": 25, "HL": 150, "HM": 125}


def liasse(exercice, actif, passif, cr, annexes=None, regime="normal"):
    """Liasse au format de module_extraction : toutes les lignes à 0, sauf celles données."""
    annexes = annexes or {}
    return {
        "fichier": f"bilan_{exercice}.pdf", "siret": "12345678900011", "exercice": exercice,
        "date_cloture": f"{exercice}-12-31", "regime": regime,
        "actif": {c: dict(zip(("brut", "amort", "net"), actif.get(c, (0, 0, 0)))) for c in ACTIF},
        "passif": {c: {"valeur": passif.get(c, 0)} for c in PASSIF},
        "compte_resultat": {c: {"valeur": cr.get(c, 0)} for c in (*COMPTE_RESULTAT, *COMPTE_RESULTAT_SUITE)},
        "annexes": {c: {"valeur": annexes.get(c, 0)} for codes in ANNEXES.values() for c in codes},
    }


@pytest.fixture
def n():
    return liasse(2023, ACTIF_2023, PASSIF_2023, CR_2023, ANNEXES_2023)


@pytest.fixture
def n1():
    return liasse(2022, ACTIF_2022, PASSIF_2022, CR_2022)


def echecs(resultats):
    return {r.id for r in resultats if r.passed is False}


def resultat(resultats, id_):
    return next(r for r in resultats if r.id == id_)


# ---------------------------------------------------------------- liasse cohérente


def test_liasse_coherente_passe_tous_les_controles(n, n1):
    resultats = controler(n, n1)
    assert echecs(resultats) == set()
    assert all(r.passed is True for r in resultats)


def test_liasse_seule_sans_controle_n1(n):
    assert not any(r.id.startswith("n1_") for r in controler(n))


# ---------------------------------------------------------------- une ligne faussée -> le bon contrôle échoue


def test_total_actif_different_du_passif(n):
    n["passif"]["EE"]["valeur"] = 150
    assert {"bilan_equilibre", "passif_total"} <= echecs(controler(n))


def test_resultat_different_entre_bilan_et_compte_de_resultat(n):
    # 10 € de plus au résultat du bilan, et le passif reste cohérent : seul le résultat est en cause
    n["passif"]["DI"]["valeur"] = 40
    n["passif"]["DL"]["valeur"] = 85
    n["passif"]["DU"]["valeur"] = 25
    n["passif"]["EC"]["valeur"] = 55
    assert echecs(controler(n)) == {"resultat_bilan"}


def test_ligne_mal_lue_dans_une_somme(n):
    # un chiffre mal lu sur les achats : le total des charges d'exploitation ne tombe plus juste
    n["compte_resultat"]["FU"]["valeur"] = 170
    assert echecs(controler(n)) == {"charges_exploitation"}


def test_brut_moins_amortissements_different_du_net(n):
    n["actif"]["AR"]["net"] = 70
    resultats = controler(n)
    assert "actif_brut_amort_net" in echecs(resultats)
    assert "AR" in resultat(resultats, "actif_brut_amort_net").detail


def test_affectation_du_resultat_desequilibree(n):
    n["annexes"]["ZD"]["valeur"] = 20
    assert echecs(controler(n)) == {"affectation_equilibre"}


def test_le_detail_donne_les_montants_et_l_ecart(n):
    n["passif"]["EE"]["valeur"] = 150
    detail = resultat(controler(n), "bilan_equilibre").detail
    assert detail == "CO = 140 €, EE = 150 €, écart −10 €"


def test_une_erreur_est_de_niveau_error(n):
    n["passif"]["EE"]["valeur"] = 150
    assert resultat(controler(n), "bilan_equilibre").niveau == "error"


# ---------------------------------------------------------------- arrondis et données absentes


def test_arrondi_a_l_euro_tolere(n):
    # la liasse arrondit chaque montant : 1 € d'écart n'est pas une erreur de lecture
    n["actif"]["AR"]["net"] = 61
    n["compte_resultat"]["GF"]["valeur"] = 161
    n["compte_resultat"]["GG"]["valeur"] = 39
    n["compte_resultat"]["GW"]["valeur"] = 34
    n["compte_resultat"]["HN"]["valeur"] = 29
    assert "actif_brut_amort_net" not in echecs(controler(n))


def test_ecart_au_dela_de_l_arrondi_signale(n):
    n["passif"]["EE"]["valeur"] = 142
    assert "bilan_equilibre" in echecs(controler(n))


def test_montant_absent_controle_impossible_pas_en_echec(n):
    n["passif"]["EE"]["valeur"] = None
    r = resultat(controler(n), "bilan_equilibre")
    assert r.passed is None
    assert "impossible" in r.detail


# ---------------------------------------------------------------- cohérence N / N-1


def test_resultat_n1_du_2058c_different_de_la_liasse_n1(n, n1):
    # 2058-C 2023 : résultat 2022 de 35, mais la liasse 2022 affiche 25
    n["annexes"]["ØD"]["valeur"] = 35
    n["annexes"]["ØF"]["valeur"] = 35
    n["annexes"]["ZD"]["valeur"] = 35
    n["annexes"]["ZH"]["valeur"] = 35
    resultats = controler(n, n1)
    assert "n1_resultat" in echecs(resultats)
    assert resultat(resultats, "n1_resultat").niveau == "warning"


def test_report_a_nouveau_n1_different(n, n1):
    n["annexes"]["ØC"]["valeur"] = 7
    n["annexes"]["ØF"]["valeur"] = 32
    n["annexes"]["ZG"]["valeur"] = 7
    n["annexes"]["ZH"]["valeur"] = 32
    assert "n1_report_a_nouveau" in echecs(controler(n, n1))


def test_variation_des_capitaux_propres_inexpliquee(n, n1):
    # 50 € de réserves en plus en 2023 sans explication (ni résultat, ni distribution)
    n1["passif"]["DG"]["valeur"] = -50
    n1["passif"]["DL"]["valeur"] = -5
    n1["passif"]["EE"]["valeur"] = 50
    assert "n1_capitaux_propres" in echecs(controler(n, n1))


def test_dividendes_expliquent_la_baisse_des_capitaux_propres(n, n1):
    # 10 € de dividendes versés sur le résultat 2022 : réserves 15 au lieu de 25, et le contrôle reste vert
    n["annexes"].update({"ZD": {"valeur": 15}, "ZE": {"valeur": 10}})
    n["passif"]["DG"]["valeur"] = 15
    n["passif"]["DL"]["valeur"] = 65
    n["passif"]["EE"]["valeur"] = 130
    n["actif"]["CF"].update(brut=20, net=20)
    n["actif"]["CJ"].update(brut=70, net=70)
    n["actif"]["CO"].update(brut=170, net=130)
    n["passif"]["DX"]["valeur"] = 30
    n["passif"]["DU"]["valeur"] = 35
    assert echecs(controler(n, n1)) == set()


def test_meme_liasse_importee_pour_deux_exercices(n):
    copie = copy.deepcopy(n)
    copie["exercice"], copie["date_cloture"] = 2022, "2022-12-31"
    resultats = controler(n, copie)
    assert "doublon_n1" in echecs(resultats)
    assert "importé deux fois" in resultat(resultats, "doublon_n1").detail


def test_regime_simplifie_controle_les_totaux(n1):
    bilan = {"regime": "simplifie", "actif": {"110": {"net": 100}}, "passif": {"180": {"valeur": 90},
                                                                            "136": {"valeur": 5}},
             "compte_resultat": {"310": {"valeur": 5}}, "annexes": {}}
    resultats = controler(bilan)
    assert {r.id for r in resultats} == {"bilan_equilibre", "resultat_bilan"}
    assert echecs(resultats) == {"bilan_equilibre"}


# ---------------------------------------------------------------- doublons dans un lot


def test_deux_liasses_du_meme_exercice(n, n1):
    copie = copy.deepcopy(n)
    copie["fichier"] = "bilan_2023_bis.pdf"
    resultats = controler_ensemble([n1, n, copie])
    assert [r.id for r in resultats] == ["doublon_exercice"]
    assert "bilan_2023_bis.pdf" in resultats[0].detail


def test_lot_sans_doublon(n, n1):
    assert controler_ensemble([n1, n]) == []
