"""Brique IA (SCRUM-100) : faits transmis au modèle, contrôle des chiffres, rapport utilisateur. Sans appel réseau."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from conftest import ENTREPRISE_A, importer
from module_rapport import (FOURNISSEURS, ConfigLLM, ConfigurationIA, Rapport, config_llm, faits_depuis_vue, generer,
                            markdown, verifier)

RAPPORT = Rapport(
    synthese="Le score global est de 72,0 sur 2022-2023.",
    interpretation="Le chiffre d'affaires passe de 1 693 700 € à 1 573 806 €.",
    points_de_vigilance=["Perte de 72 715 € en 2023."],
    questions_cedant=["Pourquoi le CA a-t-il baissé sur 3 exercices ?"],
    documents_a_demander=["Balance âgée clients."],
    prochaines_actions=["Rencontrer l'expert-comptable."],
)
FAITS = {"exercices": [2022, 2023], "ca": ["1 693 700 €", "1 573 806 €"], "rn": "-72 715 €", "score": "72,0"}


def test_chiffres_presents_dans_les_faits():
    assert verifier(RAPPORT, FAITS) == []


def test_chiffre_invente_signale():
    r = RAPPORT.model_copy(update={"synthese": "Le CA atteint 1 700 000 € et la marge 12,5 %."})
    assert verifier(r, FAITS) == ["12,5", "1700000"]


def faux_client(*contenus, finish_reason="stop"):
    """Client compatible OpenAI qui renvoie les contenus donnés, un par appel, et garde les appels."""
    appels, restants = [], list(contenus)

    def create(**kwargs):
        appels.append(kwargs)
        message = SimpleNamespace(content=restants.pop(0), refusal=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))), appels


CONFIG = ConfigLLM("mistral-large-latest", FOURNISSEURS["mistral"], "cle-de-test", "mistral")


def test_generer_transmet_les_faits_et_lit_le_json():
    client, appels = faux_client(RAPPORT.model_dump_json())
    assert generer(FAITS, client, CONFIG) == RAPPORT
    assert appels[0]["model"] == "mistral-large-latest"
    assert "1 573 806 €" in appels[0]["messages"][1]["content"]
    assert "points_de_vigilance" in appels[0]["messages"][0]["content"]   # le schéma est donné au modèle


def test_json_entoure_de_texte_accepte():
    client, _ = faux_client("Voici le rapport :\n```json\n" + RAPPORT.model_dump_json() + "\n```")
    assert generer(FAITS, client, CONFIG) == RAPPORT


def test_reponse_invalide_redemandee_une_fois():
    client, appels = faux_client("pas du JSON", RAPPORT.model_dump_json())
    assert generer(FAITS, client, CONFIG) == RAPPORT
    assert len(appels) == 2 and "invalide" in appels[1]["messages"][-1]["content"]


def test_reponse_toujours_invalide():
    client, _ = faux_client('{"synthese": "incomplet"}', "toujours rien")
    with pytest.raises(RuntimeError):
        generer(FAITS, client, CONFIG)


def test_refus_du_modele():
    client, _ = faux_client("", finish_reason="content_filter")
    with pytest.raises(RuntimeError):
        generer(FAITS, client, CONFIG)


@pytest.mark.parametrize("modele, fournisseur, base_url, nom", [
    ("anthropic/claude-opus-5-5", "anthropic", "https://api.anthropic.com/v1/", "claude-opus-5-5"),
    ("openai/gpt-5", "openai", "https://api.openai.com/v1", "gpt-5"),
    ("openrouter/meta-llama/llama-4", "openrouter", "https://openrouter.ai/api/v1", "meta-llama/llama-4"),
])
def test_config_fournisseur_deduit_du_modele(modele, fournisseur, base_url, nom):
    c = config_llm({"VALEXIA_LLM_MODEL": modele, "VALEXIA_LLM_API_KEY": "k"})
    assert (c.fournisseur, c.base_url, c.modele, c.api_key) == (fournisseur, base_url, nom, "k")
    assert c.libelle == modele


def test_config_fournisseur_personnalise():
    c = config_llm({"VALEXIA_LLM_MODEL": "mon-modele", "VALEXIA_LLM_API_KEY": "k",
                    "VALEXIA_LLM_BASE_URL": "https://llm.exemple.fr/v1"})
    assert (c.fournisseur, c.base_url, c.modele) == ("personnalisé", "https://llm.exemple.fr/v1", "mon-modele")


def test_config_ollama_sans_cle():
    c = config_llm({"VALEXIA_LLM_MODEL": "ollama/llama3.1"})
    assert c.base_url == "http://localhost:11434/v1" and c.modele == "llama3.1"


@pytest.mark.parametrize("env", [
    {},                                                          # pas de modèle
    {"VALEXIA_LLM_MODEL": "openai/gpt-5"},                       # pas de clé
    {"VALEXIA_LLM_MODEL": "inconnu/x", "VALEXIA_LLM_API_KEY": "k"},   # fournisseur inconnu
    {"VALEXIA_LLM_MODEL": "gpt-5", "VALEXIA_LLM_API_KEY": "k"},       # pas de préfixe ni d'adresse
])
def test_config_incomplete(env):
    with pytest.raises(ConfigurationIA):
        config_llm(env)


def test_faits_et_rapport_sur_entreprise_a(app_vide, monkeypatch):
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    vue = main._view(store.list_companies()[0]["id"])
    faits = faits_depuis_vue(vue)
    assert faits["exercices"] == [2022, 2023]
    assert faits["chiffres_cles"]["Chiffre d'affaires"] == {2022: "1 693 700 €", 2023: "1 573 806 €"}
    md = markdown(faits, RAPPORT, verifier(RAPPORT, faits))
    assert "| Chiffre d'affaires | 1 693 700 € | 1 573 806 € |" in md
    assert "Rapport financier – ENTREPRISE-A" in md


def test_api_sans_configuration(app_vide, monkeypatch):
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2023]])
    for var in ("VALEXIA_LLM_MODEL", "VALEXIA_LLM_API_KEY", "VALEXIA_LLM_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(HTTPException) as e:
        main.rapport(store.list_companies()[0]["id"])
    assert e.value.status_code == 503 and "VALEXIA_LLM_MODEL" in e.value.detail


def test_api_rapport_joignable_en_http(app_vide, monkeypatch):
    # la route doit passer avant la route « /api/{path} » qui attrape les adresses inconnues
    from fastapi.testclient import TestClient

    import module_rapport
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    monkeypatch.setenv("VALEXIA_LLM_MODEL", "mistral/mistral-large-latest")
    monkeypatch.setenv("VALEXIA_LLM_API_KEY", "cle-de-test")
    monkeypatch.setattr(module_rapport, "generer", lambda faits, config=None: RAPPORT)
    r = TestClient(main.app).post(f"/api/companies/{store.list_companies()[0]['id']}/rapport")
    assert r.status_code == 200, r.text
    assert r.json()["filename"] == "rapport_ENTREPRISE-A.md"
    assert "mistral/mistral-large-latest" in r.json()["markdown"]
