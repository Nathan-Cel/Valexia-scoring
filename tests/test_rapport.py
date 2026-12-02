"""Brique IA (SCRUM-100) : références citables, faits transmis au modèle, contrôle, rapport. Sans appel réseau."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from conftest import ENTREPRISE_A, importer
from module_rapport import (FOURNISSEURS, ConfigLLM, ConfigurationIA, Point, Rapport, Theme, Vigilance, config_llm,
                            constats, faits_depuis_vue, generer, markdown, references_depuis_vue, remplacer_references,
                            verifier)

REFS = {
    "CA_2022": {"valeur": "1 693 700 €"}, "CA_2023": {"valeur": "1 573 806 €"},
    "RN_2023": {"valeur": "-72 715 €"}, "SCORE_GLOBAL": {"valeur": "72/100 (B)"},
}
FAITS = {"exercices_analyses": [2022, 2023], "references": {k: v["valeur"] for k, v in REFS.items()},
         "moteur": {"recommandation": "À approfondir"}, "entreprise": "ENTREPRISE-A"}
RAPPORT = Rapport(
    titre="Entreprise solide, activité en léger recul",
    synthese="Le score global atteint {{SCORE_GLOBAL}} sur 2022-2023.",
    points_forts=[Point(titre="Activité soutenue", detail="Le CA reste élevé ({{CA_2023}}).")],
    points_de_vigilance=[Vigilance(titre="Perte", detail="Une perte de {{RN_2023}} en 2023.", gravite="majeur")],
    analyse=[Theme(theme="Activité et marges", tendance="degradation",
                   analyse="Le chiffre d'affaires passe de {{CA_2022}} à {{CA_2023}}.")],
    questions_cedant=["Pourquoi le CA a-t-il baissé sur 3 exercices ?"],
    documents_a_demander=["Balance âgée clients."],
    prochaines_actions=["Rencontrer l'expert-comptable."],
)


def test_controle_sans_anomalie():
    assert verifier(RAPPORT, FAITS, REFS) == {"references_inconnues": [], "nombres_non_verifies": []}


def test_chiffre_ecrit_en_clair_ou_reference_inventee_signales():
    r = RAPPORT.model_copy(update={"synthese": "Le CA atteint 1 700 000 € et la marge {{R02.4_2023}} ; 12,5 % en 2023."})
    assert verifier(r, FAITS, REFS) == {"references_inconnues": ["R02.4_2023"],
                                        "nombres_non_verifies": ["12,5", "1700000"]}


def test_chiffre_exact_mais_ecrit_en_clair_signale():
    """Cas réel (Groq, ENTREPRISE-A) : « -14 % » existe dans les faits, mais sur 2023-2025, pas sur 2024-2025."""
    r = RAPPORT.model_copy(update={"synthese": "Le CA baisse de {{CA_2022}} à {{CA_2023}} (-14 %), soit 1 573 806 €."})
    assert verifier(r, {**FAITS, "alertes": ["CA : -14 %"]}, REFS)["nombres_non_verifies"] == ["14", "1573806"]


def test_annees_et_petits_nombres_admis():
    r = RAPPORT.model_copy(update={"synthese": "Sur 3 exercices, de 2022 à 2023, le CA recule ({{CA_2023}})."})
    assert verifier(r, FAITS, REFS)["nombres_non_verifies"] == []


def test_constats_du_moteur():
    """Profil ENTREPRISE-B : EBE négatif mais bénéfice en 2024, résultat porté par des reprises, trésorerie excédentaire."""
    brut = {"EBE_2024": -109086, "RN_2024": 96185, "RE_2024": 54751, "REPRISES_2024": 198904,
            "EBE_2025": 67999, "RN_2025": 145514, "RE_2025": 221977, "REPRISES_2025": 193903,
            "DETTE_NETTE_2025": -547351, "CAF_2025": 199107, "FCF_2025": 148961, "CP_2025": 500000,
            "SCORE_2024": 40.0, "SCORE_2025": 84.4}
    vue = {"exercises": [{"exercice": 2024}, {"exercice": 2025}]}
    texte = " | ".join(constats(vue, {k: {"brut": v} for k, v in brut.items()}))
    assert "VALEXIA Score par exercice : {{SCORE_2024}} puis {{SCORE_2025}}" in texte
    assert "2024 : l'EBE est négatif ({{EBE_2024}}) mais le résultat net est positif ({{RN_2024}})" in texte
    assert "2025 : le résultat d'exploitation ({{RE_2025}}) dépasse l'EBE ({{EBE_2025}}), avec des reprises" in texte
    assert "Dette nette négative en 2025" in texte
    assert "free cash flow est négatif" not in texte and "Capitaux propres négatifs" not in texte
    # cash consommé et capitaux propres négatifs
    brut.update(FCF_2025=-20000, CP_2025=-1000)
    texte = " | ".join(constats(vue, {k: {"brut": v} for k, v in brut.items()}))
    assert "free cash flow est négatif ({{FCF_2025}})" in texte and "Capitaux propres négatifs en 2025" in texte


def test_constats_cash_venu_du_bfr_et_ca_en_baisse():
    """Profil ENTREPRISE-A 2023-2025 : CAF négative mais free cash flow positif grâce à la baisse du BFR."""
    brut = {"CA_2023": 1573806, "CA_2024": 1350052, "CA_2025": 1347936, "EBE_2025": -52337,
            "CAF_2025": -56626, "FCF_2025": 39855, "BFR_EXP_2024": 469763, "BFR_EXP_2025": 369552}
    vue = {"exercises": [{"exercice": 2023}, {"exercice": 2024}, {"exercice": 2025}]}
    texte = " | ".join(constats(vue, {k: {"brut": v} for k, v in brut.items()}))
    assert "Chiffre d'affaires en baisse à chaque exercice : {{CA_2023}}, puis {{CA_2024}}, puis {{CA_2025}}" in texte
    assert "ce cash vient de la baisse du BFR ({{BFR_EXP_2024}} puis {{BFR_EXP_2025}})" in texte
    assert "ce n'est pas un point fort" in texte


def test_references_remplacees_par_leur_valeur():
    assert remplacer_references("De {{CA_2022}} à {{ CA_2023 }} ({{X_1}}).", REFS) == \
        "De 1 693 700 € à 1 573 806 € ([donnée inconnue])."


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
    assert "{{CA_2025}}" in appels[0]["messages"][0]["content"]           # la consigne de citation aussi
    assert appels[0]["max_tokens"] and appels[0]["response_format"] == {"type": "json_object"}


def test_mode_json_refuse_par_le_modele():
    class Refus(Exception):
        status_code = 400
    appels = []

    def create(**kw):
        appels.append(kw)
        if "response_format" in kw:
            raise Refus("response_format non pris en charge")
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
            content=RAPPORT.model_dump_json(), refusal=None))])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    assert generer(FAITS, client, ConfigLLM("x/y", FOURNISSEURS["openrouter"], "k", "openrouter")) == RAPPORT
    assert "response_format" in appels[0] and "response_format" not in appels[1]


def test_parametres_propres_au_fournisseur():
    client, appels = faux_client(RAPPORT.model_dump_json())
    generer(FAITS, client, ConfigLLM("openai/gpt-oss-120b", FOURNISSEURS["groq"], "k", "groq"))
    assert "max_completion_tokens" in appels[0] and "max_tokens" not in appels[0]
    client, appels = faux_client(RAPPORT.model_dump_json())
    generer(FAITS, client, ConfigLLM("claude-opus-5-5", FOURNISSEURS["anthropic"], "k", "anthropic"))
    assert "response_format" not in appels[0]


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


def test_references_et_faits_sur_entreprise_a(app_vide):
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    vue = main._view(store.list_companies()[0]["id"])
    refs = references_depuis_vue(vue)
    ca = refs["CA_2023"]
    assert (ca["valeur"], ca["nature"], ca["cle"], ca["exercice"]) == ("1 573 806 €", "donnee", "CA", 2023)
    assert ca["page"] and ca["pdf_exercise"] == ca["exercise_id"]          # retrouvable dans le PDF
    assert refs["EBE_2023"]["nature"] == "agregat" and refs["EBE_2023"]["page"] is None
    assert refs["SCORE_2023"]["valeur"] == "64,9/100 (C)"
    assert refs["R02.4_2023"]["nature"] == "ratio" and refs["R02.4_2023"]["appreciation"] in ("good", "medium", "bad")
    assert "SCORE_GLOBAL" in refs and "CONFIANCE" in refs and "FAMILLE_R05" in refs
    assert refs["RE_2023"]["nature"] == "donnee" and refs["RE_2023"]["page"]          # soldes lus dans la liasse
    faits = faits_depuis_vue(vue, refs)
    assert faits["exercices_analyses"] == [2022, 2023]
    assert faits["references"]["CA_2023"] == "Chiffre d'affaires 2023 : 1 573 806 €"
    assert faits["moteur"]["score_dernier_exercice"] == "{{SCORE_2023}}"
    # les évolutions de la tendance citent les références, pas des nombres
    assert all("{{" in e for e in faits["tendance"]["evolutions"])
    md = markdown(faits, RAPPORT, verifier(RAPPORT, faits, refs), refs, "groq/openai/gpt-oss-120b")
    assert "| Chiffre d'affaires | 1 693 700 € | 1 573 806 € |" in md
    assert "Rapport financier – ENTREPRISE-A" in md and "{{" not in md and "groq/openai/gpt-oss-120b" in md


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
    corps = r.json()
    assert corps["filename"] == "rapport_ENTREPRISE-A.md" and corps["modele"] == "mistral/mistral-large-latest"
    assert corps["rapport"]["points_de_vigilance"][0]["gravite"] == "majeur"
    assert corps["references"]["CA_2023"]["page"] and corps["controle"]["references_inconnues"] == []
    assert corps["exercices"] == [2022, 2023]


def test_pdf_sur_entreprise_a(app_vide):
    from app.backend import analysis
    from module_rapport.pdf import pdf
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    vue = main._view(store.list_companies()[0]["id"])
    refs = references_depuis_vue(vue)
    faits = faits_depuis_vue(vue, refs)
    octets = pdf(faits, RAPPORT, verifier(RAPPORT, faits, refs), refs, analysis.glossary(),
                 {e["id"]: e["fichier"] for e in vue["exercises"]}, "groq/openai/gpt-oss-120b", "2026-12-02T16:15")
    assert octets.startswith(b"%PDF") and b"/Link" in octets        # chiffres liés à l'annexe des sources


def test_pdf_police_standard(monkeypatch):
    """Sans police TrueType (Helvetica) : les caractères absents sont remplacés, pas d'erreur."""
    from module_rapport import pdf as module_pdf
    monkeypatch.setattr(module_pdf, "POLICES", [])
    monkeypatch.setattr(module_pdf, "_police", None)
    assert module_pdf._propre("2023‑2025 → ≈") == "2023-2025 -> ~"


def test_api_rapport_pdf(app_vide):
    from fastapi.testclient import TestClient
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2022], ENTREPRISE_A[2023]])
    client = TestClient(main.app)
    url = f"/api/companies/{store.list_companies()[0]['id']}/rapport/pdf"
    r = client.post(url, json={"rapport": RAPPORT.model_dump(), "modele": "groq/openai/gpt-oss-120b"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert 'filename="rapport_ENTREPRISE-A.pdf"' in r.headers["content-disposition"] and r.content.startswith(b"%PDF")
    assert client.post(url, json={"rapport": {"titre": "incomplet"}}).status_code == 422
