"""Brique IA (SCRUM-100) : faits transmis au modèle, contrôle des chiffres, rapport utilisateur. Sans appel réseau."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from conftest import ENTREPRISE_A, importer
from module_rapport import Rapport, faits_depuis_vue, generer, markdown, verifier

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


def test_generer_transmet_les_faits_et_lit_la_sortie_structuree():
    appels = {}

    def parse(**kwargs):
        appels.update(kwargs)
        return SimpleNamespace(stop_reason="end_turn", parsed_output=RAPPORT)

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
    assert generer(FAITS, client) is RAPPORT
    assert appels["output_format"] is Rapport
    assert "1 573 806 €" in appels["messages"][0]["content"]


def test_refus_du_modele():
    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(
        parse=lambda **_: SimpleNamespace(stop_reason="refusal", parsed_output=None))))
    with pytest.raises(RuntimeError):
        generer(FAITS, client)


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


def test_api_sans_cle(app_vide, monkeypatch):
    main, store = app_vide
    importer(main, [ENTREPRISE_A[2023]])
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(HTTPException) as e:
        main.rapport(store.list_companies()[0]["id"])
    assert e.value.status_code == 503
