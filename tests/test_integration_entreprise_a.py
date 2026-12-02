"""Tests d'intégration (SCRUM-78) : toute la chaîne sur les vrais PDF ENTREPRISE-A (exercices 2022 et 2023).

PDF -> extraction -> liaison N-1 -> 66 ratios -> VALEXIA score, sans rien simuler.

Deux références :
  - des montants relevés à l'œil sur les pages imprimées du PDF (2050 à 2053), indépendants du code ;
  - les CSV de output/, produits par la pipeline : ils détectent toute régression sur les 66 ratios.

Ces tests ont besoin de poppler (pdftotext -bbox). Sans lui, ils sont ignorés (skipped), pas en échec.
Lancer seulement eux : python -m pytest -m integration
"""
from __future__ import annotations

import csv
from pathlib import Path

import pytest
from conftest import poppler_disponible

ROOT = Path(__file__).resolve().parent.parent
PDF = {2022: ROOT / "testing_doc" / "BILAN 2021  2022.pdf", 2023: ROOT / "testing_doc" / "BILAN 2022  2023.pdf"}


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not poppler_disponible(), reason="poppler (pdftotext -bbox) introuvable"),
]


# ---------------------------------------------------------------- données (extraites une seule fois)


@pytest.fixture(scope="module")
def bilans():
    from module_extraction import extract_folder
    return {b["exercice"]: b for b in extract_folder(str(ROOT / "testing_doc"))}


@pytest.fixture(scope="module")
def resultats(bilans):
    from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent
    tous = list(bilans.values())
    return {ex: calculer_tout(donnees_depuis_liasse(b, trouver_precedent(b, tous))) for ex, b in bilans.items()}


# ---------------------------------------------------------------- 1. identification des liasses


def test_deux_exercices_de_la_meme_entreprise(bilans):
    assert sorted(bilans) == [2022, 2023]
    for b in bilans.values():
        assert b["entreprise"] == "ENTREPRISE-A"
        assert b["siret"] == "90000000100053"
        assert b["duree_mois"] == 12
        assert b["regime"] == "normal"
        assert b["formulaires_manquants"] == []
    assert bilans[2022]["date_cloture"] == "2022-09-30"
    assert bilans[2023]["date_cloture"] == "2023-09-30"


def test_pages_des_formulaires(bilans):
    # traçabilité : page du PDF où chaque formulaire a été trouvé
    assert {f: bilans[2023]["pages"][f] for f in ("2050", "2051", "2052", "2053")} == \
        {"2050": 41, "2051": 42, "2052": 43, "2053": 44}
    assert {f: bilans[2022]["pages"][f] for f in ("2050", "2051", "2052", "2053")} == \
        {"2050": 35, "2051": 36, "2052": 37, "2053": 38}


# ---------------------------------------------------------------- 2. montants relevés à l'œil sur le PDF

LU_2023 = {
    # 2052 (page 43)
    ("compte_resultat", "FC"): 469_801, ("compte_resultat", "FL"): 1_573_806, ("compte_resultat", "FM"): 39_241,
    ("compte_resultat", "FP"): 116_626, ("compte_resultat", "FQ"): 34, ("compte_resultat", "FS"): 11_221,
    ("compte_resultat", "FT"): 0, ("compte_resultat", "FU"): 909_754,
    ("compte_resultat", "FV"): -5_296,           # imprimé « (5 296) »
    ("compte_resultat", "FW"): 192_022, ("compte_resultat", "FX"): 13_261, ("compte_resultat", "FY"): 240_433,
    ("compte_resultat", "FZ"): 86_790, ("compte_resultat", "GA"): 15_375, ("compte_resultat", "GC"): 16_207,
    ("compte_resultat", "GE"): 161_773, ("compte_resultat", "GG"): 88_166, ("compte_resultat", "GR"): 1_153,
    ("compte_resultat", "GU"): 1_153, ("compte_resultat", "GW"): 87_012,
    # 2053 (page 44)
    ("compte_resultat", "HB"): 600, ("compte_resultat", "HF"): 46_456, ("compte_resultat", "HK"): 0,
    ("compte_resultat", "HN"): 41_005, ("compte_resultat", "A1"): 1_192,
    # 2051 (page 42)
    ("passif", "DA"): 8_000, ("passif", "DI"): 41_005, ("passif", "DL"): 358_652, ("passif", "DU"): 35_505,
    ("passif", "DV"): 60_747, ("passif", "DX"): 267_631, ("passif", "DY"): 70_505, ("passif", "DZ"): 6_198,
    ("passif", "EA"): 29_275, ("passif", "EC"): 469_860, ("passif", "EE"): 828_513, ("passif", "EH"): 0,
}

LU_2022 = {
    # 2052 (page 37)
    ("compte_resultat", "FC"): 653_081, ("compte_resultat", "FL"): 1_693_700, ("compte_resultat", "FM"): 15_403,
    ("compte_resultat", "FP"): 0, ("compte_resultat", "FQ"): 7, ("compte_resultat", "FU"): 937_067,
    ("compte_resultat", "FV"): 12_447, ("compte_resultat", "FW"): 228_617, ("compte_resultat", "FX"): 18_249,
    ("compte_resultat", "FY"): 284_976, ("compte_resultat", "FZ"): 94_348, ("compte_resultat", "GA"): 11_799,
    ("compte_resultat", "GC"): 22_954, ("compte_resultat", "GE"): 3_341, ("compte_resultat", "GG"): 95_312,
    ("compte_resultat", "GR"): 508, ("compte_resultat", "GW"): 94_804,
    # 2051 (page 36)
    ("passif", "DA"): 8_000, ("passif", "DG"): 214_187, ("passif", "DI"): 94_660, ("passif", "DL"): 317_648,
    ("passif", "DU"): 21_524, ("passif", "DV"): 60_398, ("passif", "DX"): 322_471, ("passif", "DY"): 81_488,
    ("passif", "DZ"): 13_774, ("passif", "EA"): 45_409, ("passif", "EC"): 545_064, ("passif", "EE"): 862_712,
}

# 2050 2023 (page 41) : code brut -> (brut, amortissements, net)
ACTIF_2023 = {
    "AR": (102_869, 86_042, 16_827), "AT": (58_358, 26_279, 32_078), "BJ": (178_522, 112_321, 66_201),
    "BL": (138_024, 0, 138_024), "BN": (144_892, 0, 144_892), "BX": (391_031, 39_161, 351_870),
    "BZ": (103_401, 0, 103_401), "CF": (23_362, 0, 23_362), "CJ": (801_473, 39_161, 762_312),
    "CO": (979_995, 151_482, 828_513),
}


@pytest.mark.parametrize("exercice, lu", [(2023, LU_2023), (2022, LU_2022)], ids=["2023", "2022"])
def test_montants_identiques_au_pdf(bilans, exercice, lu):
    ecarts = {f"{s} {c}": (attendu, bilans[exercice][s][c]["valeur"])
              for (s, c), attendu in lu.items() if bilans[exercice][s][c]["valeur"] != attendu}
    assert ecarts == {}, "montant extrait différent du PDF (attendu, extrait)"


def test_actif_brut_amortissements_net(bilans):
    actif = bilans[2023]["actif"]
    ecarts = {c: (attendu, (actif[c]["brut"], actif[c]["amort"], actif[c]["net"]))
              for c, attendu in ACTIF_2023.items() if (actif[c]["brut"], actif[c]["amort"], actif[c]["net"]) != attendu}
    assert ecarts == {}


# ---------------------------------------------------------------- 3. cohérence comptable


@pytest.mark.parametrize("exercice", [2022, 2023])
def test_bilan_equilibre(bilans, exercice):
    b = bilans[exercice]
    assert b["actif"]["CO"]["net"] == b["passif"]["EE"]["valeur"]


@pytest.mark.parametrize("exercice", [2022, 2023])
def test_resultat_identique_au_bilan_et_au_compte_de_resultat(bilans, exercice):
    b = bilans[exercice]
    assert b["compte_resultat"]["HN"]["valeur"] == b["passif"]["DI"]["valeur"]


@pytest.mark.parametrize("exercice", [2022, 2023])
def test_brut_moins_amortissements_egal_net(bilans, exercice):
    # à 1 € près : la liasse arrondit chaque montant à l'euro, et le PDF ENTREPRISE-A imprime par exemple
    # AT 2023 : 58 358 − 26 279 = 32 078 (au lieu de 32 079). Les futurs contrôles comptables
    # (SCRUM-92) devront tolérer cet arrondi.
    for code, ligne in bilans[exercice]["actif"].items():
        if None not in (ligne["brut"], ligne["amort"], ligne["net"]):
            assert abs(ligne["brut"] - ligne["amort"] - ligne["net"]) <= 1, code


# ---------------------------------------------------------------- 4. liaison N-1


def test_donnees_n1_lues_sur_la_liasse_2022(bilans):
    from module_ratios import donnees_depuis_liasse, trouver_precedent
    precedent = trouver_precedent(bilans[2023], list(bilans.values()))
    assert precedent is bilans[2022]
    data = donnees_depuis_liasse(bilans[2023], precedent)
    assert data["CA_N1"]["value"] == 1_693_700
    assert data["RN_N1"]["value"] == 94_660
    assert data["CP_N1"]["value"] == 317_648


def test_premier_exercice_sans_n1(bilans):
    from module_ratios import trouver_precedent
    assert trouver_precedent(bilans[2022], list(bilans.values())) is None


def test_croissance_du_ca(resultats):
    # (1 573 806 − 1 693 700) / 1 693 700, calculé à la main
    assert resultats[2023]["R01.1"].value == pytest.approx(-0.07078821515)


def test_traçabilite_jusqu_a_la_page(bilans):
    from module_ratios import donnees_depuis_liasse
    data = donnees_depuis_liasse(bilans[2023])
    assert data["CA"]["page"] == 43        # 2052
    assert data["CP"]["page"] == 42        # 2051
    assert data["RN"]["page"] == 44        # 2053
    assert data["DISPO"]["page"] == 41     # 2050


# ---------------------------------------------------------------- 5. ratios et score (non-régression)


@pytest.mark.parametrize("exercice", [2022, 2023])
def test_66_ratios_identiques_au_csv_de_reference(resultats, exercice):
    with open(ROOT / "output" / f"ratios_ENTREPRISE-A_{exercice}.csv", encoding="utf-8") as f:
        reference = {row["id"]: row for row in csv.DictReader(f)}
    assert set(reference) == set(resultats[exercice])
    ecarts = {}
    for rid, r in resultats[exercice].items():
        ref = reference[rid]
        valeur_ref = float(ref["valeur"]) if ref["valeur"] else None
        if ref["status"] != r.status.value or (valeur_ref is not None and r.value != pytest.approx(valeur_ref)):
            ecarts[rid] = ((ref["status"], valeur_ref), (r.status.value, r.value))
    assert ecarts == {}, "ratio différent de la référence ((statut, valeur) attendus, obtenus)"


def test_nombre_de_ratios_calcules(resultats):
    # 2022 n'a pas de N-1 : moins de ratios calculables (voir choses_manquantes_bdd.md)
    ok = {ex: sum(r.status.value == "ok" for r in res.values()) for ex, res in resultats.items()}
    assert ok == {2022: 49, 2023: 60}


def test_score_valexia(resultats):
    from module_score import calculer_score
    s22, s23 = calculer_score(resultats[2022]), calculer_score(resultats[2023])
    assert (s22.score, s22.classe) == (78.9, "B")
    assert (s23.score, s23.classe) == (64.9, "C")
    assert s22.plafonds_appliques == s23.plafonds_appliques == []


def test_score_valexia_ponderation_0_1_0(resultats):
    # anciens poids de l'équipe (SCRUM-96) : 2023 restait en B ; le cash, noté 46,5, pèse plus avec les poids Akbi
    from module_score import calculer_score
    s22, s23 = (calculer_score(resultats[ex], "equipe-0.1.0") for ex in (2022, 2023))
    assert (s22.score, s22.classe) == (77.9, "B")
    assert (s23.score, s23.classe) == (66.8, "B")


# ---------------------------------------------------------------- 6. les deux chemins d'extraction concordent


@pytest.mark.parametrize("exercice", [2022, 2023])
def test_interface_et_pipeline_extraient_la_meme_liasse(bilans, exercice):
    # l'interface (app/backend/analysis.py) a sa propre extraction, plus tolérante : elle doit lire les mêmes montants
    from app.backend.analysis import extraire
    bilan_app, notes = extraire(str(PDF[exercice]), PDF[exercice].name)
    assert notes == []
    for section in ("actif", "passif", "compte_resultat", "annexes"):
        assert bilan_app[section] == bilans[exercice][section], section


# ---------------------------------------------------------------- 7. contrôles comptables (SCRUM-92)


def test_controles_comptables_sur_entreprise_a(bilans):
    from module_controles import controler, controler_ensemble
    for exercice, precedent in ((2022, None), (2023, bilans[2022])):
        resultats = controler(bilans[exercice], precedent)
        assert [r for r in resultats if r.passed is not True] == [], exercice
    assert controler_ensemble(bilans.values()) == []


def test_resultat_2022_repris_au_2058c_2023(bilans):
    # la « colonne N-1 » de la liasse 2023 : le 2058-C reprend le résultat 2022 (94 660)
    assert bilans[2023]["annexes"]["ØD"]["valeur"] == 94_660 == bilans[2022]["compte_resultat"]["HN"]["valeur"]


def _vue(bilan, precedent=None):
    from app.backend.analysis import _exercise_view
    ligne = lambda b, i: {"id": i, "bilan": b, "notes": [], "filename": "bilan.pdf", "overrides": {}}  # noqa: E731
    return _exercise_view(ligne(bilan, 2), ligne(precedent, 1) if precedent else None, {})


def test_interface_sans_alerte_comptable_sur_entreprise_a(bilans):
    notes = _vue(bilans[2023], bilans[2022])["notes"]
    assert [n for n in notes if n["code"].startswith("controle_")] == []


def test_interface_signale_une_liasse_incoherente(bilans):
    import copy
    faux = copy.deepcopy(bilans[2023])
    faux["passif"]["EE"]["valeur"] += 1_000     # total passif mal lu
    notes = _vue(faux, bilans[2022])["notes"]
    assert notes[0]["level"] == "error"
    assert notes[0]["code"] == "controle_bilan_equilibre"
    assert "828 513 €" in notes[0]["message"] and "829 513 €" in notes[0]["message"]
