"""module_rapport – brique IA (SCRUM-100) : rapport financier utilisateur sur les 3 derniers exercices.

Le moteur calcule, l'IA interprète : le modèle ne reçoit que les faits vérifiés calculés par les autres modules
(scores, tendance, alertes, chiffres clés, ratios) et n'a pas le droit d'en produire d'autres. Chaque nombre du
texte généré est ensuite comparé aux faits ; ceux qui n'y figurent pas sont signalés dans le rapport.

    from module_rapport import faits_depuis_vue, generer, verifier, markdown
    faits = faits_depuis_vue(vue)                 # vue : analysis.company_view(...)
    rapport = generer(faits)                      # appel à Claude (ANTHROPIC_API_KEY)
    print(markdown(faits, rapport, verifier(rapport, faits)))
"""
from __future__ import annotations

import json
import re

from pydantic import BaseModel, Field

MODELE = "claude-opus-5-5"
VERSION = "0.1.0"

CONSIGNES = """Tu es analyste financier pour VALEXIA, une plateforme d'aide à la reprise de PME. Tu rédiges, en français,
le rapport destiné au repreneur à partir des faits ci-dessous, calculés et vérifiés par le moteur VALEXIA.

Règles impératives :
- N'utilise aucun chiffre qui ne figure pas dans les faits, et recopie-les exactement comme ils sont écrits
  (même arrondi, même unité). Ne calcule rien toi-même : ni moyenne, ni variation, ni ratio.
- Si une information manque dans les faits, dis qu'elle manque au lieu de la supposer.
- Interprète : explique ce que les chiffres signifient pour un repreneur, relie les tendances et les alertes.
- Un risque récent n'est jamais compensé par de bonnes années précédentes.
- Le score n'est pas un feu vert : si le Confidence Score est faible ou la recommandation suspendue, dis-le.
- Ton sobre et factuel, phrases courtes, pas de jargon inutile."""


class Rapport(BaseModel):
    synthese: str = Field(description="Synthèse des 3 exercices en un paragraphe : santé, évolution, verdict prudent.")
    interpretation: str = Field(description="Interprétation des ratios et des tendances, 2 à 4 paragraphes.")
    points_de_vigilance: list[str] = Field(description="Risques à retenir, du plus grave au moins grave.")
    questions_cedant: list[str] = Field(description="Questions précises à poser au cédant.")
    documents_a_demander: list[str] = Field(description="Documents à demander pour lever les doutes.")
    prochaines_actions: list[str] = Field(description="Prochaines actions du repreneur, dans l'ordre.")


# ---------------------------------------------------------------- faits vérifiés


def _nombre(x: float, decimales: int = 0) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


def _eur(x: float | None) -> str | None:
    return None if x is None else _nombre(x) + " €"


UNITES = {"pct": lambda v: _nombre(100 * v, 1) + " %", "x": lambda v: _nombre(v, 2) + " x",
          "days": lambda v: _nombre(v) + " j", "eur": lambda v: _nombre(v) + " €",
          "months": lambda v: _nombre(v, 1) + " mois"}

CHIFFRES_CLES = {"CA": "Chiffre d'affaires", "EBE": "EBE comptable", "RN": "Résultat net", "CAF": "CAF",
                 "FCF": "Free cash flow", "TRESO_NETTE": "Trésorerie nette", "DETTE_NETTE": "Dette nette",
                 "CP": "Capitaux propres"}


def faits_depuis_vue(vue: dict) -> dict:
    """Les faits transmis au modèle, déjà mis en forme : il n'a qu'à les recopier."""
    resume, exercices = vue["resume"], vue["exercises"][-3:]
    dernier = vue["exercises"][-1]
    unites = {m["id"]: m["unit"] for m in vue["catalog"]}
    ratio = lambda n: {"ratio": n["nom"], "valeur": None if n["valeur"] is None else UNITES[unites[n["id"]]](n["valeur"]),
                       "note": _nombre(n["note"], 1)}
    g, t = resume["score_global"], resume["tendance"]
    return {
        "entreprise": vue["name"],
        "exercices": [e["exercice"] for e in exercices],
        "score_par_exercice": [{"exercice": e["exercice"], "score": None if e["score"]["score"] is None
                                else _nombre(e["score"]["score"], 1), "niveau": e["score"]["classe"]} for e in exercices],
        "score_global_3_ans": g and {"score": _nombre(g["score"], 1), "niveau": g["classe"], "appreciation": g["appreciation"],
                                     "ramene_au_dernier_exercice": g["regle"]},
        "recommandation": dernier["score"]["recommandation"],
        "confidence_score": _nombre(100 * resume["confiance"]) + " %",
        "tendance": t and {"niveau": t["niveau"], "depuis": t["depuis"],
                           "indicateurs": [f"{s['label']} : {_eur(s['avant'])} → {_eur(s['apres'])}" for s in t["signaux"]],
                           "ruptures": t["ruptures"]},
        "alertes": [{"niveau": r["niveau"], "titre": r["titre"], "explication": r["explication"]}
                    for r in resume["risques"] if r["type"] == "alerte"],
        "chiffres_cles": {label: {e["exercice"]: _eur(e["kpis"][k]) for e in exercices} for k, label in CHIFFRES_CLES.items()},
        "ebe_retraite": {e["exercice"]: _eur(e["ebe"]["ebe_retraite"]) for e in exercices if e["ebe"]["lignes"]},
        "notes_des_familles": {f["nom"]: None if f["note"] is None else _nombre(f["note"], 1) for f in dernier["score"]["familles"]},
        "ratios_forts": [ratio(n) for n in resume["forces"]],
        "ratios_faibles": [ratio(r) for r in resume["risques"] if r["type"] == "ratio"],
        "verifications_prevues": [v["texte"] for v in resume["verifications"]],
    }


# ---------------------------------------------------------------- génération


def generer(faits: dict, client=None) -> Rapport:
    """Rapport rédigé par Claude à partir des faits (structured output validé par Pydantic)."""
    import anthropic

    client = client or anthropic.Anthropic()
    reponse = client.beta.messages.parse(
        model=MODELE,
        max_tokens=16000,
        output_config={"effort": "high"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",   # si le modèle refuse, l'API relance la requête sur un modèle de repli
        system=CONSIGNES,
        messages=[{"role": "user", "content": "Faits vérifiés (JSON) :\n" + json.dumps(faits, ensure_ascii=False, indent=1)}],
        output_format=Rapport,
    )
    if reponse.stop_reason == "refusal" or reponse.parsed_output is None:
        raise RuntimeError(f"Le modèle n'a pas produit de rapport (arrêt : {reponse.stop_reason}).")
    return reponse.parsed_output


# ---------------------------------------------------------------- contrôle des chiffres

# nombre écrit à la française : 1 347 936 ; -52 337 ; 35,6 ; 2025
_NOMBRE = re.compile(r"(?<![\w,])-?\d{1,3}(?:[  ]\d{3})+(?:,\d+)?|(?<![\w,])-?\d+(?:,\d+)?")


def _nombres(texte: str) -> set[str]:
    return {re.sub(r"[  ]", "", n).lstrip("-") for n in _NOMBRE.findall(texte)}


def verifier(rapport: Rapport, faits: dict) -> list[str]:
    """Nombres du rapport absents des faits (le signe n'est pas comparé : « une perte de 72 715 € »).
    Les petits entiers (jusqu'à 10) sont admis : « 3 exercices », « 2 alertes »."""
    connus = _nombres(json.dumps(faits, ensure_ascii=False))
    texte = " ".join([rapport.synthese, rapport.interpretation, *rapport.points_de_vigilance, *rapport.questions_cedant,
                      *rapport.documents_a_demander, *rapport.prochaines_actions])
    return sorted(n for n in _nombres(texte) - connus if not (n.isdigit() and int(n) <= 10))


# ---------------------------------------------------------------- rapport utilisateur


def markdown(faits: dict, rapport: Rapport, non_verifies: list[str]) -> str:
    liste = lambda items: "\n".join(f"- {i}" for i in items) or "- Aucun."
    g = faits["score_global_3_ans"]
    exercices = faits["exercices"]
    lignes = [f"| {label} | " + " | ".join(v.get(ex) or "—" for ex in exercices) + " |"
              for label, v in faits["chiffres_cles"].items()]
    avertissement = ("" if not non_verifies else
                     "\n> **Attention** : ces nombres du texte ne figurent pas dans les données calculées et n'ont pas pu "
                     "être vérifiés : " + ", ".join(non_verifies) + ".\n")
    return f"""# Rapport financier – {faits["entreprise"]}

Exercices analysés : {", ".join(map(str, exercices))}. Score global sur 3 ans : {g["score"] + " / 100, niveau " + g["niveau"] if g else "non calculable"}.
Recommandation : {faits["recommandation"]}. Confidence Score : {faits["confidence_score"]}.
{avertissement}
## Synthèse

{rapport.synthese}

## Interprétation

{rapport.interpretation}

## Chiffres clés

| | {" | ".join(map(str, exercices))} |
|---|{"---:|" * len(exercices)}
{chr(10).join(lignes)}

## Points de vigilance

{liste(rapport.points_de_vigilance)}

## Questions à poser au cédant

{liste(rapport.questions_cedant)}

## Documents à demander

{liste(rapport.documents_a_demander)}

## Prochaines actions

{liste(rapport.prochaines_actions)}

---
Texte rédigé par IA ({MODELE}) à partir des seuls calculs du moteur VALEXIA ; chiffres contrôlés automatiquement.
Rapport version {VERSION}. Le détail des calculs est dans l'interface (rapport technique).
"""
