"""Interface (API) : import des liasses d'une entreprise et contrôle de la série d'exercices (SCRUM-93).

Base temporaire remplie avec les PDF ENTREPRISE-A (2022 et 2023) : il manque l'exercice clos le 30/09/2021.
"""
from __future__ import annotations

from conftest import ENTREPRISE_A, importer


def test_import_groupe_des_liasses_d_une_entreprise(app_vide):
    main, store = app_vide
    resultats = importer(main, [ENTREPRISE_A[2023], ENTREPRISE_A[2022]])     # dans le désordre, en un seul dépôt
    assert [r["status"] for r in resultats] == ["ok", "ok"]
    assert len(store.list_companies()) == 1
    vue = main._view(store.list_companies()[0]["id"])
    assert [e["exercice"] for e in vue["exercises"]] == [2022, 2023]


def test_exercice_manquant_signale_sur_le_dernier_exercice(app_vide):
    main, store = app_vide
    importer(main, list(ENTREPRISE_A.values()))
    vue = main._view(store.list_companies()[0]["id"])
    notes = {n["code"]: n for n in vue["exercises"][-1]["notes"]}
    assert notes["serie_exercices_presents"]["level"] == "warning"
    assert "30/09/2021" in notes["serie_exercices_presents"]["message"]
    # l'exercice 2022 n'est pas le dernier : la série n'y est pas signalée une deuxième fois
    assert not any(n["code"].startswith("serie_") for n in vue["exercises"][0]["notes"])


def test_exercice_manquant_dans_les_verifications_de_l_executive_summary(app_vide):
    main, store = app_vide
    importer(main, list(ENTREPRISE_A.values()))
    vue = main._view(store.list_companies()[0]["id"])
    textes = [v["texte"] for v in vue["resume"]["verifications"]]
    assert any("liasses manquantes" in t and "30/09/2021" in t for t in textes)
    assert {c["id"]: c["passed"] for c in vue["controles_serie"]} == {
        "meme_entreprise": True, "exercices_presents": False, "duree_12_mois": True,
        "meme_date_cloture": True, "meme_regime": True}


def test_siege_demenage_rattache_a_la_meme_entreprise(app_vide):
    # une entreprise existe déjà avec un autre SIRET mais le même SIREN (ancien siège) : la liasse y est rattachée
    main, store = app_vide
    ancien = store.create_company("90000000199999", "ENTREPRISE-A (ancien siège)")
    [r] = importer(main, [ENTREPRISE_A[2023]])
    assert r["status"] == "ok" and r["company_id"] == ancien and r["created"] is False


def test_liasse_d_une_autre_entreprise_refusee(app_vide):
    main, store = app_vide
    autre = store.create_company("99999999900011", "Autre société")
    [r] = importer(main, [ENTREPRISE_A[2023]], company_id=autre)
    assert r["status"] == "error" and r["code"] == "siret_different"
    assert "SIREN 900000001" in r["message"]


def test_meme_liasse_importee_deux_fois(app_vide):
    main, _ = app_vide
    importer(main, [ENTREPRISE_A[2023]])
    [r] = importer(main, [ENTREPRISE_A[2023]])
    assert r["status"] == "doublon"
