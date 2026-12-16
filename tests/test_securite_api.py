"""L'API locale refuse les modifications envoyées par une autre page web ouverte dans le navigateur."""
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app.backend import main, store
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "valexia.db")
    monkeypatch.setattr(store, "PDF_DIR", tmp_path / "pdfs")
    store.init()
    return TestClient(main.app)


@pytest.mark.parametrize("origine", ["https://site-malveillant.example", "http://localhost.example.com", "null"])
def test_modification_depuis_un_autre_site_refusee(client, origine):
    r = client.post("/api/companies/1/restore", headers={"Origin": origine})
    assert r.status_code == 403
    r = client.post("/api/upload", headers={"Origin": origine},
                    files={"files": ("bilan.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 403


@pytest.mark.parametrize("origine", ["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:5173",
                                     "http://[::1]:8000"])
def test_interface_locale_acceptee(client, origine):
    # 409 : la requête arrive jusqu'à la route (l'entreprise n'existe pas)
    assert client.post("/api/companies/1/restore", headers={"Origin": origine}).status_code == 409


def test_sans_origine_et_lecture_acceptees(client):
    # sans en-tête Origin : outils en ligne de commande, tests ; les lectures ne modifient rien
    assert client.post("/api/companies/1/restore").status_code == 409
    assert client.get("/api/companies", headers={"Origin": "https://site-malveillant.example"}).status_code == 200
