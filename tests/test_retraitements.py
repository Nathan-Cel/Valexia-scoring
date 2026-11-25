"""Tests de l'EBE retraité (module_ratios/retraitements.py) et de son API (base temporaire)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from module_ratios.retraitements import CATEGORIES, ebe_normatif, multiples, tableau_de_passage  # noqa: E402


def r(montant, statut="valide", categorie="loyer", libelle="x", id_=None):
    return {"id": id_, "montant": montant, "statut": statut, "categorie": categorie, "libelle": libelle}


# ------------------------------------------------------------------ tableau de passage
def test_seuls_les_retraitements_valides_comptent():
    p = tableau_de_passage(100_000, [r(20_000), r(-30_000, categorie="remuneration_dirigeant"),
                                     r(5_000, statut="propose"), r(99_999, statut="rejete")])
    assert p["total_retraitements"] == -10_000
    assert p["ebe_retraite"] == 90_000
    assert [l["montant"] for l in p["lignes"]] == [20_000, -30_000]
    assert (p["en_attente"], p["en_attente_montant"]) == (1, 5_000)


def test_sans_retraitement_l_ebe_retraite_egale_le_comptable():
    p = tableau_de_passage(-52_337, [])
    assert p["ebe_retraite"] == -52_337 and p["lignes"] == []


def test_ebe_comptable_inconnu():
    assert tableau_de_passage(None, [r(1)])["ebe_retraite"] is None


def test_categories_demandees_par_m_akbi():
    for cle in ("remuneration_dirigeant", "famille", "management_fees", "depenses_personnelles",
                "non_recurrent", "loyer", "prestations_externes", "charges_manquantes"):
        assert cle in CATEGORIES


# ------------------------------------------------------------------ EBE normatif
def test_normatif_pondere_50_30_20_sur_les_3_derniers():
    n = ebe_normatif([(2021, 999), (2022, 100), (2023, 200), (2024, 300)])
    assert n["exercices"] == [2022, 2023, 2024]
    assert n["moyenne_ponderee"] == pytest.approx(0.5 * 300 + 0.3 * 200 + 0.2 * 100)
    assert n["moyenne_simple"] == pytest.approx(200)
    assert n["alerte"] is None


def test_normatif_renormalise_avec_deux_exercices():
    n = ebe_normatif([(2024, 100), (2025, 200)])
    assert n["ponderation"] == [0.625, 0.375]
    assert n["moyenne_ponderee"] == pytest.approx((0.5 * 200 + 0.3 * 100) / 0.8)


def test_normatif_ignore_les_exercices_sans_ebe():
    assert ebe_normatif([(2024, None), (2025, 100)])["exercices"] == [2025]
    assert ebe_normatif([(2025, None)]) is None


def test_alerte_si_le_dernier_exercice_decroche():
    n = ebe_normatif([(2023, 165_000), (2024, 45_000), (2025, -52_000)])
    assert n["alerte"] and "2025" in n["alerte"]


# ------------------------------------------------------------------ multiples
def test_multiples_sur_ebe_retraite():
    m = multiples(100_000, 1_000_000, 500_000, 50_000)
    assert m == {"taux_ebe_retraite": 0.1, "prix_sur_ebe_retraite": 5.0, "ve_sur_ebe_retraite": 5.5}


def test_pas_de_multiple_sur_un_ebe_negatif_ou_sans_prix():
    assert multiples(-1, 100, 500, 0)["prix_sur_ebe_retraite"] is None
    assert multiples(100, 100, None, 0)["ve_sur_ebe_retraite"] is None


# ------------------------------------------------------------------ API (base temporaire, PDF ENTREPRISE-A)
@pytest.fixture
def api(tmp_path, monkeypatch):
    """Base et dossier de PDF temporaires, remplis en important les PDF ENTREPRISE-A par l'API : le test ne dépend
    ni de la base locale de chacun, ni de données saisies à la main."""
    from conftest import poppler_disponible
    if not poppler_disponible():
        pytest.skip("poppler (pdftotext -bbox) introuvable")
    from starlette.datastructures import UploadFile

    from app.backend import main, store
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "valexia.db")
    monkeypatch.setattr(store, "PDF_DIR", tmp_path / "pdfs")
    store.init()
    pdfs = [ROOT / "testing_doc" / n for n in ("BILAN 2021  2022.pdf", "BILAN 2022  2023.pdf")]
    fichiers = [open(p, "rb") for p in pdfs]
    try:
        res = main.upload([UploadFile(file=f, filename=p.name) for f, p in zip(fichiers, pdfs)],
                          company_id=None, replace=False)
    finally:
        for f in fichiers:
            f.close()
    assert [r["status"] for r in res["results"]] == ["ok", "ok"]
    return main, store.list_companies()[0]["id"]


def test_api_ajout_validation_suppression(api):
    main, company_id = api
    ex = main._view(company_id)["exercises"][-1]
    base = ex["ebe"]["ebe_comptable"]
    v = main.add_retraitement(ex["id"], main.RetraitementIn(categorie="loyer", libelle="Loyer au-dessus du marché",
                                                           montant=12_000, source="bail", justification="murs du cédant"))
    e = next(x for x in v["exercises"] if x["id"] == ex["id"])
    rid = e["ebe"]["retraitements"][-1]["id"]
    assert e["ebe"]["ebe_retraite"] == base and e["ebe"]["en_attente"] == 1   # proposé : pas encore compté
    v = main.patch_retraitement(rid, main.RetraitementIn(statut="valide"))
    e = next(x for x in v["exercises"] if x["id"] == ex["id"])
    assert e["ebe"]["ebe_retraite"] == base + 12_000
    assert e["ebe"]["ebe_comptable"] == base                                  # l'historique n'est pas modifié
    v = main.delete_retraitement(rid)
    e = next(x for x in v["exercises"] if x["id"] == ex["id"])
    assert e["ebe"]["ebe_retraite"] == base


def test_api_refuse_une_categorie_inconnue(api):
    main, company_id = api
    ex = main._view(company_id)["exercises"][-1]
    with pytest.raises(main.HTTPException) as err:
        main.add_retraitement(ex["id"], main.RetraitementIn(categorie="inconnue", libelle="x", montant=1))
    assert err.value.status_code == 422
