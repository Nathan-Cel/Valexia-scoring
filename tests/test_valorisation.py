"""Valorisation approfondie et faisabilité du financement (SCRUM-106)."""
import pytest

from module_valorisation import annuite, cash_flow_disponible, financement, valorisation


def test_valeur_d_entreprise_et_multiples_sur_chaque_ebe():
    v = valorisation(900_000, 100_000, {"EBE comptable": 200_000, "EBE retraité": 250_000, "EBE normatif": -1})
    assert v["valeur_entreprise"] == 1_000_000
    comptable, retraite, normatif = v["multiples"]
    assert (comptable["prix_sur_ebe"], comptable["ve_sur_ebe"]) == (4.5, 5.0)
    assert (retraite["prix_sur_ebe"], retraite["ve_sur_ebe"]) == (3.6, 4.0)
    assert normatif["prix_sur_ebe"] is None     # EBE négatif : pas de multiple


def test_van_detaillee_avec_flux_et_taux():
    v = valorisation(1000, 0, {}, wacc=0.10, fcf_prev=[550, 605])
    van = v["van"]
    assert [round(f["actualise"], 6) for f in van["flux"]] == [500, 500]
    assert van["taux"] == 0.10 and van["van"] == pytest.approx(0)
    assert van["tri"] == pytest.approx(0.10)
    assert valorisation(1000, 0, {})["van"] is None


def test_annuite():
    assert annuite(100_000, 0, 5) == 20_000
    assert annuite(100_000, 0.05, 7) == pytest.approx(17_281.98, abs=0.01)
    assert annuite(0, 0.05, 7) == 0


def test_cash_flow_disponible():
    # 200 000 − 25 % × (200 000 − 50 000) − 50 000
    assert cash_flow_disponible(200_000, 50_000, 0.25) == 112_500


def test_financement_faisable():
    f = financement(prix=900_000, apport=300_000, dette=600_000, taux=0.0, duree=7,
                    ebe_normatif=200_000, dotations=50_000)
    assert f["service_dette"] == pytest.approx(600_000 / 7)
    assert f["dscr"] == pytest.approx(112_500 / (600_000 / 7))
    assert f["levier"] == 3.0
    assert f["faisable"] and all(c["ok"] for c in f["controles"])


def test_financement_non_faisable_signale_chaque_probleme():
    f = financement(prix=1_000_000, apport=100_000, dette=800_000, taux=0.05, duree=7, credit_vendeur=50_000,
                    duree_credit_vendeur=2, besoin_bfr=50_000, ebe_normatif=150_000, dotations=50_000)
    ok = {c["libelle"]: c["ok"] for c in f["controles"]}
    assert ok == {"Ressources = besoins": False, "Apport ≥ 30 % des besoins": False,
                  "Dette d'acquisition ≤ 4 années d'EBE normatif": False, "Capacité de remboursement (DSCR ≥ 1,25)": False}
    assert not f["faisable"]
    assert "écart -100 000 €" in f["controles"][0]["detail"]


def test_ebe_normatif_inconnu():
    f = financement(prix=900_000, apport=300_000, dette=600_000, taux=0.04, duree=7)
    assert f["dscr"] is None and f["levier"] is None and f["faisable"]


def test_api_valorisation_et_financement(app_vide):
    from conftest import ENTREPRISE_A, importer
    from app.backend.main import CompanyPatch, ParamsIn

    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    cid = store.list_companies()[0]["id"]
    assert main._view(cid)["valorisation"] is None                 # sans prix
    vue = main.patch_company(cid, CompanyPatch(params=ParamsIn(PRIX=900_000, APPORT=300_000, DETTE_ACQ=600_000,
                                                               TAUX_DETTE=0.045, DUREE_DETTE=7)))
    v = vue["valorisation"]
    assert [m["ebe"] for m in v["multiples"]] == ["EBE comptable", "EBE retraité", "EBE normatif"]
    assert v["financement"]["ressources"]["total"] == 900_000
    assert v["financement"]["dscr"] is not None


def test_api_refuse_un_montant_negatif(app_vide):
    from fastapi import HTTPException

    from conftest import ENTREPRISE_A, importer
    from app.backend.main import CompanyPatch, ParamsIn

    main, store = app_vide
    importer(main, [ENTREPRISE_A[2023]])
    with pytest.raises(HTTPException):
        main.patch_company(store.list_companies()[0]["id"], CompanyPatch(params=ParamsIn(APPORT=-1)))
