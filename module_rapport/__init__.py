"""module_rapport – brique IA (SCRUM-100) : rapport financier utilisateur sur les 3 derniers exercices.

Le moteur calcule, l'IA interprète : le modèle ne reçoit que les faits vérifiés calculés par les autres modules
(scores, tendance, alertes, chiffres clés, ratios). Il n'écrit aucun chiffre lui-même : il cite chaque chiffre par
sa référence ({{CA_2025}}), que l'interface remplace par la valeur exacte, cliquable jusqu'à sa source dans le PDF.
Tout nombre écrit en clair et absent des faits, et toute référence inconnue, sont signalés.

    from module_rapport import references_depuis_vue, faits_depuis_vue, generer, verifier, markdown
    refs = references_depuis_vue(vue)             # vue : analysis.company_view(...)
    faits = faits_depuis_vue(vue, refs)
    rapport = generer(faits)                      # appel au modèle configuré (voir ci-dessous)
    print(markdown(faits, rapport, verifier(rapport, faits, refs), refs))

Fournisseur au choix : tout service qui expose l'API « chat completions » compatible OpenAI (OpenAI, Anthropic,
Mistral, Gemini, Groq, OpenRouter, DeepSeek, Ollama en local...). Deux variables d'environnement suffisent :

    VALEXIA_LLM_MODEL="anthropic/claude-opus-5-5"     # fournisseur/modèle (fournisseurs connus : FOURNISSEURS)
    VALEXIA_LLM_API_KEY="..."                         # clé du fournisseur (inutile pour Ollama)

Pour un autre fournisseur compatible : VALEXIA_LLM_BASE_URL="https://.../v1" et VALEXIA_LLM_MODEL="nom-du-modele".
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from module_ratios import FIELDS

VERSION = "0.3.0"

# préfixe du modèle -> adresse de l'API compatible OpenAI du fournisseur
FOURNISSEURS = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1/",
    "mistral": "https://api.mistral.ai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "ollama": "http://localhost:11434/v1",
}
SANS_CLE = ("ollama",)   # fournisseurs locaux : pas de clé
TENTATIVES = 2           # une réponse qui n'est pas un JSON valide est redemandée une fois


class ConfigurationIA(RuntimeError):
    """Modèle ou clé non configurés."""


@dataclass
class ConfigLLM:
    modele: str          # nom du modèle tel que l'attend le fournisseur (sans le préfixe)
    base_url: str
    api_key: str
    fournisseur: str     # préfixe connu, ou "personnalisé"

    @property
    def libelle(self) -> str:
        return f"{self.fournisseur}/{self.modele}" if self.fournisseur != "personnalisé" else self.modele


def config_llm(env: dict | None = None) -> ConfigLLM:
    """Configuration lue dans l'environnement (VALEXIA_LLM_MODEL, VALEXIA_LLM_API_KEY, VALEXIA_LLM_BASE_URL)."""
    env = os.environ if env is None else env
    modele = (env.get("VALEXIA_LLM_MODEL") or "").strip()
    cle = (env.get("VALEXIA_LLM_API_KEY") or "").strip()
    base_url = (env.get("VALEXIA_LLM_BASE_URL") or "").strip()
    if not modele:
        raise ConfigurationIA("définir VALEXIA_LLM_MODEL (ex. « anthropic/claude-opus-5-5 », « openai/gpt-5 », "
                              "« mistral/mistral-large-latest ») avant de lancer l'interface")
    prefixe, _, reste = modele.partition("/")
    if base_url:
        fournisseur = "personnalisé"
    elif prefixe in FOURNISSEURS and reste:
        fournisseur, modele, base_url = prefixe, reste, FOURNISSEURS[prefixe]
    else:
        raise ConfigurationIA(f"fournisseur inconnu dans « {modele} » : écrire fournisseur/modèle avec un fournisseur "
                              f"parmi {', '.join(FOURNISSEURS)}, ou définir VALEXIA_LLM_BASE_URL")
    if not cle and fournisseur not in SANS_CLE:
        raise ConfigurationIA("définir VALEXIA_LLM_API_KEY (clé API du fournisseur) avant de lancer l'interface")
    return ConfigLLM(modele, base_url, cle or "sans-cle", fournisseur)


# paramètres qui diffèrent d'un fournisseur à l'autre : nom de la limite de sortie, mode JSON disponible
LIMITE_SORTIE = {"openai": "max_completion_tokens", "groq": "max_completion_tokens"}   # sinon max_tokens
MODE_JSON = {"openai", "groq", "mistral", "deepseek", "gemini", "ollama", "openrouter"}
MAX_SORTIE = 8000      # le rapport fait 2 000 à 3 000 jetons ; une limite basse ménage les quotas par minute


# ---------------------------------------------------------------- consignes et structure du rapport

CONSIGNES = """Tu es analyste financier senior, spécialiste de la reprise de PME. Pour VALEXIA, tu rédiges en français le
rapport destiné à un repreneur, à partir des faits ci-dessous, calculés et vérifiés par le moteur VALEXIA.

Les chiffres :
- N'écris jamais un montant, un ratio, un pourcentage, une variation ou un score toi-même. Cite chaque chiffre par sa
  référence entre doubles accolades, exactement comme dans « references » : {{CA_2025}}, {{R02.4_2025}},
  {{SCORE_GLOBAL}}. La référence sera remplacée par la valeur exacte, cliquable jusqu'à sa source dans la liasse.
  Exemple : « Le chiffre d'affaires recule de {{CA_2024}} à {{CA_2025}} et l'EBE devient négatif ({{EBE_2025}}). »
- Une croissance se cite par son ratio ({{R01.1_2025}}), un score par sa référence ({{SCORE_2025}}), jamais en clair.
- N'invente aucune référence et ne calcule rien : ni moyenne, ni variation, ni écart. Les années (2025) et les petits
  nombres (« 3 exercices ») peuvent s'écrire en clair.
- Respecte le signe et le sens de chaque valeur : une valeur faible mais positive n'est pas négative ; une dette nette
  négative signifie que la trésorerie dépasse les dettes financières (aucun endettement net).
- Si une information manque, dis qu'elle manque au lieu de la supposer.

L'analyse :
- Les « constats » du moteur sont établis : appuie-toi d'abord sur eux, puis sur les alertes, la tendance et les
  ruptures. Un risque récent n'est jamais compensé par de bonnes années précédentes.
- Interprète : explique ce que chaque chiffre signifie pour un repreneur et relie les causes aux effets
  (activité → marges → cash → dette → trésorerie). Distingue ce qui vient de l'activité courante (EBE) de ce qui
  n'est pas récurrent (reprises de provisions, transferts de charges, éléments financiers ou exceptionnels).
- Ne contredis pas la recommandation du moteur : explique-la. Le score n'est pas un feu vert : si le Confidence
  Score est faible ou si des données manquent, dis-le.
- Chaque titre doit être exact et justifié par son détail. Ne présente pas en point fort ce qu'un constat qualifie
  de ponctuel ou de non récurrent. Une évolution se cite avec les références des deux exercices qu'elle compare.
- Les questions au cédant et les documents à demander visent les risques et constats identifiés, pas des
  généralités. Les actions sont concrètes et réalisables par un repreneur.
- Ton sobre et factuel, phrases courtes, termes financiers expliqués simplement (on dit « la CAF »)."""

THEMES = ("Activité et marges", "Rentabilité et cash", "Structure financière", "Trésorerie et BFR")
Gravite = Literal["critique", "majeur", "attention"]
Sens = Literal["amelioration", "stable", "degradation", "contraste"]


class Point(BaseModel):
    titre: str = Field(description="Titre court (6 mots au plus), sans chiffre.")
    detail: str = Field(description="1 à 3 phrases d'explication, avec les références {{...}} des chiffres.")


class Vigilance(Point):
    gravite: Gravite = Field(description="critique, majeur ou attention : reprendre la gravité de l'alerte du moteur.")


class Theme(BaseModel):
    theme: str = Field(description="Un des thèmes : " + ", ".join(THEMES) + ".")
    tendance: Sens = Field(description="Évolution sur les exercices : amelioration, stable, degradation ou contraste.")
    analyse: str = Field(description="2 à 4 phrases d'interprétation, avec les références {{...}}.")


class Rapport(BaseModel):
    titre: str = Field(description="Verdict en une phrase de 15 mots au plus, sans chiffre.")
    synthese: str = Field(description="4 à 6 phrases : santé, évolution sur les exercices, principal risque, "
                                      "verdict prudent, avec les références {{...}}.")
    points_forts: list[Point] = Field(description="2 à 4 points forts, du plus important au moins important.")
    points_de_vigilance: list[Vigilance] = Field(description="2 à 5 risques, du plus grave au moins grave.")
    analyse: list[Theme] = Field(description="Une entrée par thème, dans cet ordre : " + ", ".join(THEMES) + ".")
    questions_cedant: list[str] = Field(description="4 à 6 questions précises au cédant, qui citent les chiffres en cause.")
    documents_a_demander: list[str] = Field(description="3 à 6 documents à demander, chacun avec sa raison.")
    prochaines_actions: list[str] = Field(description="3 à 5 actions du repreneur, dans l'ordre où les mener.")

    def textes(self) -> list[str]:
        """Tous les textes du rapport, pour le contrôle des chiffres."""
        return [self.titre, self.synthese,
                *(t for p in self.points_forts for t in (p.titre, p.detail)),
                *(t for p in self.points_de_vigilance for t in (p.titre, p.detail)),
                *(t.analyse for t in self.analyse),
                *self.questions_cedant, *self.documents_a_demander, *self.prochaines_actions]


# ---------------------------------------------------------------- références : les chiffres citables


def _nombre(x: float, decimales: int = 0) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


UNITES = {"pct": lambda v: _nombre(100 * v, 1) + " %", "x": lambda v: _nombre(v, 2) + " x",
          "days": lambda v: _nombre(v) + " j", "eur": lambda v: _nombre(v) + " €",
          "months": lambda v: _nombre(v, 1) + " mois"}

CHIFFRES_CLES = {"CA": "Chiffre d'affaires", "EBE": "EBE comptable", "RN": "Résultat net", "CAF": "CAF",
                 "FCF": "Free cash flow", "TRESO_NETTE": "Trésorerie nette", "DETTE_NETTE": "Dette nette",
                 "CP": "Capitaux propres", "BFR_EXP": "BFR d'exploitation"}
# soldes intermédiaires utiles à l'analyse : d'où vient le résultat (activité courante ou éléments non récurrents)
SOLDES = {"VA": "Valeur ajoutée", "RE": "Résultat d'exploitation", "RCAI": "Résultat courant avant impôts",
          "REPRISES": "Reprises de provisions et transferts de charges"}
APPRECIATION = {"good": "bon", "medium": "à surveiller", "bad": "faible"}
GRAVITE = {"critical": "critique", "major": "majeur", "warning": "attention"}
TENDANCE = {"amelioration_forte": "amélioration significative", "amelioration": "amélioration modérée",
            "stable": "stabilité", "degradation": "dégradation modérée", "degradation_forte": "dégradation significative"}

REF = re.compile(r"\{\{\s*([A-Za-z0-9_.]+)\s*\}\}")


def references_depuis_vue(vue: dict) -> dict[str, dict]:
    """Chiffres que le modèle peut citer, sur les 3 derniers exercices : {référence: description}.

    Chaque référence garde de quoi retrouver sa source : l'exercice, la clé du glossaire et, pour une donnée lue
    dans la liasse, la page du PDF.
    """
    exercices = vue["exercises"][-3:]
    if not exercices:
        return {}
    catalogue = {m["id"]: m for m in vue["catalog"]}
    dernier = exercices[-1]
    refs: dict[str, dict] = {}

    def ajouter(ref, libelle, e, brut, unite, nature, cle, valeur=None, source=None, appreciation=None, exercice=True):
        if brut is None:
            return
        source = source or {}
        refs[ref] = {"id": ref, "libelle": libelle, "exercice": e["exercice"] if exercice else None, "brut": brut,
                     "unite": unite, "valeur": valeur or UNITES[unite](brut), "nature": nature, "cle": cle,
                     "exercise_id": e["id"], "page": source.get("page"), "pdf_exercise": source.get("pdf_exercise"),
                     "appreciation": appreciation}

    for e in exercices:
        ex = e["exercice"]
        sig = {x["key"]: x["value"] for x in e.get("sig", [])}
        for cle, libelle in {**CHIFFRES_CLES, **SOLDES}.items():
            source = e["values"].get(cle) or {}
            brut = e["kpis"][cle] if cle in e["kpis"] else source.get("value", sig.get(cle))
            if isinstance(brut, (int, float)):
                ajouter(f"{cle}_{ex}", libelle, e, brut, "eur", "donnee" if cle in FIELDS else "agregat", cle,
                        source=source)
        if e["ebe"]["lignes"]:   # sans retraitement validé, l'EBE retraité répète l'EBE comptable
            ajouter(f"EBE_RETRAITE_{ex}", "EBE retraité", e, e["ebe"]["ebe_retraite"], "eur", "agregat", "EBE_RETRAITE")
        s = e["score"]
        if s["score"] is not None:
            ajouter(f"SCORE_{ex}", "VALEXIA Score", e, s["score"], "pct", "score", "SCORE",
                    valeur=f"{_nombre(s['score'], 1)}/100 ({s['classe']})")
        for rid, r in e["ratios"].items():
            meta = catalogue.get(rid)
            # ratios P1 sur chaque exercice ; tous les ratios calculés sur le dernier ; valorisation à part
            if (not meta or r["status"] != "ok" or r["value"] is None or meta["famille"] == "R09"
                    or (e is not dernier and meta["priority"] != "P1")):
                continue
            ajouter(f"{rid}_{ex}", meta["name"], e, r["value"], meta["unit"], "ratio", rid,
                    appreciation=r.get("rating"))

    for f in dernier["score"]["familles"]:
        if f["note"] is not None:
            ajouter(f"FAMILLE_{f['id']}", f"Note « {f['nom']} »", dernier, f["note"], "pct", "famille", f["id"],
                    valeur=f"{_nombre(f['note'], 1)}/100")
    resume = vue.get("resume") or {}
    if g := resume.get("score_global"):
        ajouter("SCORE_GLOBAL", f"VALEXIA Score global sur {len(g['exercices'])} exercices", dernier, g["score"],
                "pct", "score", "SCORE_GLOBAL", valeur=f"{_nombre(g['score'], 1)}/100 ({g['classe']})", exercice=False)
    if resume.get("confiance") is not None:
        ajouter("CONFIANCE", "Confidence Score", dernier, resume["confiance"], "pct", "score", "CONFIANCE",
                valeur=_nombre(100 * resume["confiance"]) + " %")
    return refs


def constats(vue: dict, refs: dict[str, dict]) -> list[str]:
    """Constats établis par le moteur (pas par le modèle) : d'où vient le résultat, signe de la dette, cash.

    Ce sont des comparaisons simples entre chiffres de la liasse, qu'un analyste ferait d'emblée et qu'un modèle de
    langage rate ou inverse facilement. Chaque constat cite ses chiffres par référence.
    """
    def v(cle, ex):
        r = refs.get(f"{cle}_{ex}")
        return None if r is None else r["brut"]

    def c(cle, ex):
        return "{{" + f"{cle}_{ex}" + "}}"

    exercices = [e["exercice"] for e in vue["exercises"][-3:]]
    if not exercices:
        return []
    dernier = exercices[-1]
    sortie = []
    scores = [ex for ex in exercices if f"SCORE_{ex}" in refs]
    if len(scores) > 1:
        sortie.append("VALEXIA Score par exercice : " + " puis ".join(c("SCORE", ex) for ex in scores) + ".")
    for ex in exercices:
        ebe, re_, rn = v("EBE", ex), v("RE", ex), v("RN", ex)
        if ebe is None:
            continue
        if ebe < 0 and rn is not None and rn > 0:
            sortie.append(f"{ex} : l'EBE est négatif ({c('EBE', ex)}) mais le résultat net est positif ({c('RN', ex)}) : "
                          "le bénéfice ne vient pas de l'activité courante.")
        elif ebe < 0:
            sortie.append(f"{ex} : l'EBE est négatif ({c('EBE', ex)}) : l'activité courante ne couvre pas ses charges.")
        if re_ is not None and re_ > ebe and re_ > 0:
            reprises = f", avec des reprises et transferts de charges de {c('REPRISES', ex)}" if v("REPRISES", ex) else ""
            sortie.append(f"{ex} : le résultat d'exploitation ({c('RE', ex)}) dépasse l'EBE ({c('EBE', ex)}){reprises} : "
                          "il est soutenu par des éléments qui ne se répètent pas forcément.")
        if rn is not None and re_ is not None and re_ > 0 and rn > 1.05 * re_:
            sortie.append(f"{ex} : le résultat net ({c('RN', ex)}) dépasse le résultat d'exploitation ({c('RE', ex)}) : "
                          "il intègre des produits financiers ou exceptionnels.")
    dette = v("DETTE_NETTE", dernier)
    if dette is not None and dette < 0:
        sortie.append(f"Dette nette négative en {dernier} ({c('DETTE_NETTE', dernier)}) : la trésorerie dépasse les "
                      "dettes financières, l'entreprise n'a pas d'endettement net.")
    ca = [v("CA", ex) for ex in exercices]
    if len(ca) >= 3 and None not in ca:
        sens = "baisse" if all(a > b for a, b in zip(ca, ca[1:])) else "hausse" if all(a < b for a, b in zip(ca, ca[1:])) else None
        if sens:
            sortie.append(f"Chiffre d'affaires en {sens} à chaque exercice : " + ", puis ".join(c("CA", ex) for ex in exercices) + ".")
    caf, fcf = v("CAF", dernier), v("FCF", dernier)
    if caf is not None and fcf is not None and caf < 0 < fcf:
        precedent = exercices[-2] if len(exercices) > 1 else None
        bfr = (f" ({c('BFR_EXP', precedent)} puis {c('BFR_EXP', dernier)})"
               if precedent and v("BFR_EXP", precedent) is not None and v("BFR_EXP", dernier) is not None else "")
        sortie.append(f"{dernier} : la CAF est négative ({c('CAF', dernier)}) mais le free cash flow est positif "
                      f"({c('FCF', dernier)}) : ce cash vient de la baisse du BFR{bfr} (stocks écoulés, créances "
                      "encaissées), pas de l'activité. Il est ponctuel : ce n'est pas un point fort.")
    if caf is not None and fcf is not None and caf > 0 > fcf:
        sortie.append(f"{dernier} : la CAF est positive ({c('CAF', dernier)}) mais le free cash flow est négatif "
                      f"({c('FCF', dernier)}) : investissements ou hausse du BFR consomment le cash.")
    cp = v("CP", dernier)
    if cp is not None and cp < 0:
        sortie.append(f"Capitaux propres négatifs en {dernier} ({c('CP', dernier)}).")
    return sortie


def faits_depuis_vue(vue: dict, refs: dict[str, dict] | None = None) -> dict:
    """Les faits transmis au modèle : le diagnostic du moteur, qui renvoie aux références des chiffres."""
    refs = references_depuis_vue(vue) if refs is None else refs
    exercices = vue["exercises"][-3:]
    dernier = vue["exercises"][-1]
    ex = dernier["exercice"]
    resume = vue["resume"]
    g, t = resume["score_global"], resume["tendance"]

    def cite(cle: str, exercice: int, brut: float | None = None) -> str:
        ref = f"{cle}_{exercice}"
        return "{{" + ref + "}}" if ref in refs else ("non disponible" if brut is None else UNITES["eur"](brut))

    return {
        "entreprise": vue["name"],
        "exercices_analyses": [e["exercice"] for e in exercices],
        "moteur": {
            "recommandation": dernier["score"]["recommandation"],
            "score_dernier_exercice": cite("SCORE", ex),
            "score_global": g and {"reference": "{{SCORE_GLOBAL}}", "niveau": g["classe"],
                                   "appreciation": g["appreciation"], "ramene_au_dernier_exercice": g["regle"]},
            "confidence_score": {"reference": "{{CONFIANCE}}", "indicatif": resume["indicatif"]},
            "garde_fous_declenches": dernier["score"]["plafonds"],
        },
        "tendance": t and {
            "niveau": TENDANCE.get(t["niveau"], t["niveau"]), "depuis": t["depuis"],
            "evolutions": [f"{s['label']} : {s['sens']} ({'favorable' if s['qualite'] == 'good' else 'défavorable'}), "
                           f"de {cite(s['key'], t['depuis'], s['avant'])} à {cite(s['key'], ex, s['apres'])}"
                           for s in t["signaux"]],
            "ruptures": t["ruptures"]},
        "constats": constats(vue, refs),
        "alertes": [{"gravite": GRAVITE.get(r["niveau"], r["niveau"]), "titre": r["titre"],
                     "explication": r["explication"], "verification": r.get("verification")}
                    for r in resume["risques"] if r["type"] == "alerte"],
        "ratios_forts": ["{{" + f"{n['id']}_{ex}" + "}} " + n["nom"] for n in resume["forces"] if f"{n['id']}_{ex}" in refs],
        "ratios_faibles": ["{{" + f"{r['id']}_{ex}" + "}} " + r["nom"] for r in resume["risques"]
                           if r["type"] == "ratio" and f"{r['id']}_{ex}" in refs],
        "verifications_prevues": [v["texte"] for v in resume["verifications"]],
        "references": {ref: f"{r['libelle']}{'' if r['exercice'] is None else ' ' + str(r['exercice'])} : {r['valeur']}"
                       + (f" ({APPRECIATION[r['appreciation']]})" if r["appreciation"] in APPRECIATION else "")
                       for ref, r in refs.items()},
    }


# ---------------------------------------------------------------- génération


def _schema() -> str:
    return json.dumps(Rapport.model_json_schema(), ensure_ascii=False, separators=(",", ":"))


def _lire_json(texte: str) -> Rapport:
    """Rapport validé à partir de la réponse : JSON seul, ou entouré de texte ou d'un bloc ```json."""
    texte = (texte or "").strip()
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut < 0 or fin < debut:
        raise ValueError("aucun objet JSON dans la réponse")
    return Rapport.model_validate_json(texte[debut:fin + 1])


def generer(faits: dict, client=None, config: ConfigLLM | None = None) -> Rapport:
    """Rapport rédigé par le modèle configuré à partir des faits, validé par Pydantic.

    client : client compatible OpenAI (openai.OpenAI) ; créé à partir de la configuration s'il n'est pas fourni.
    """
    config = config or config_llm()
    if client is None:
        import openai

        client = openai.OpenAI(api_key=config.api_key, base_url=config.base_url)
    options = {LIMITE_SORTIE.get(config.fournisseur, "max_tokens"): MAX_SORTIE}
    if config.fournisseur in MODE_JSON:
        options["response_format"] = {"type": "json_object"}
    messages = [
        {"role": "system", "content": CONSIGNES + "\n\nRéponds uniquement par un objet JSON conforme à ce schéma, "
                                                 "sans texte autour :\n" + _schema()},
        {"role": "user", "content": "Faits vérifiés (JSON) :\n" + json.dumps(faits, ensure_ascii=False, separators=(",", ":"))},
    ]
    erreur = None
    for _ in range(TENTATIVES):
        try:
            reponse = client.chat.completions.create(model=config.modele, messages=messages, **options)
        except Exception as e:
            # mode JSON refusé par ce modèle (requête invalide) : on redemande sans, la consigne suffit
            if getattr(e, "status_code", None) != 400 or "response_format" not in options:
                raise
            options.pop("response_format")
            reponse = client.chat.completions.create(model=config.modele, messages=messages, **options)
        choix = reponse.choices[0]
        texte = choix.message.content or ""
        if getattr(choix, "finish_reason", None) == "content_filter" or getattr(choix.message, "refusal", None):
            raise RuntimeError("Le modèle a refusé de rédiger le rapport.")
        try:
            return _lire_json(texte)
        except (ValueError, ValidationError) as e:
            erreur = e
            # on redemande une fois, en montrant au modèle ce qui n'allait pas
            messages += [{"role": "assistant", "content": texte},
                         {"role": "user", "content": f"Réponse invalide ({str(e)[:300]}). Renvoie uniquement l'objet "
                                                     "JSON demandé, conforme au schéma."}]
    raise RuntimeError(f"Le modèle n'a pas produit de rapport valide : {str(erreur)[:300]}")


# ---------------------------------------------------------------- contrôle des chiffres

# nombre écrit à la française : 1 347 936 ; -52 337 ; 35,6 ; 2025
_NOMBRE = re.compile(r"(?<![\w,])-?\d{1,3}(?:[  ]\d{3})+(?:,\d+)?|(?<![\w,])-?\d+(?:,\d+)?")


def _nombres(texte: str) -> set[str]:
    return {re.sub(r"[  ]", "", n).lstrip("-") for n in _NOMBRE.findall(texte)}


# montant, pourcentage ou ratio écrit en clair : « 1 347 936 € », « -14 % », « 2,3 x », « 93 jours »
_CHIFFRE_UNITE = re.compile(r"(?<![\w,{])(-?\d{1,3}(?:[  ]\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?)\s?(?:%|€|k€|M€|x\b|j\b|jours\b|mois\b|pts?\b)")


def verifier(rapport: Rapport, faits: dict, refs: dict[str, dict]) -> dict:
    """Contrôle du rapport : références inconnues, et nombres que le modèle a écrits lui-même au lieu de les citer.

    Sont signalés les nombres absents des faits, et tout montant, pourcentage ou ratio écrit en clair, même présent
    dans les faits : le modèle a pu le rattacher à la mauvaise période. Le signe n'est pas comparé ; les petits
    entiers (jusqu'à 10) et les années sont admis.
    """
    texte = " ".join(rapport.textes())
    inconnues = sorted({ref for ref in REF.findall(texte) if ref not in refs})
    libre = REF.sub(" ", texte)
    connus = _nombres(json.dumps(faits, ensure_ascii=False))
    absents = {n for n in _nombres(libre) - connus if not (n.isdigit() and (int(n) <= 10 or 1990 <= int(n) <= 2100))}
    en_clair = {re.sub(r"[  ]", "", n).lstrip("-") for n in _CHIFFRE_UNITE.findall(libre)}
    return {"references_inconnues": inconnues, "nombres_non_verifies": sorted(absents | en_clair)}


# ---------------------------------------------------------------- rapport utilisateur (Markdown)


def remplacer_references(texte: str, refs: dict[str, dict]) -> str:
    """Le texte avec la valeur exacte à la place de chaque référence."""
    return REF.sub(lambda m: refs[m.group(1)]["valeur"] if m.group(1) in refs else "[donnée inconnue]", texte)


def markdown(faits: dict, rapport: Rapport, controle: dict, refs: dict[str, dict],
             modele: str = "modèle de langage") -> str:
    r = lambda texte: remplacer_references(texte, refs)
    liste = lambda items: "\n".join(f"- {r(i)}" for i in items) or "- Aucun."
    m = faits["moteur"]
    exercices = faits["exercices_analyses"]
    lignes = []
    for cle, libelle in CHIFFRES_CLES.items():
        valeurs = [refs.get(f"{cle}_{ex}", {}).get("valeur", "—") for ex in exercices]
        if any(v != "—" for v in valeurs):
            lignes.append(f"| {libelle} | " + " | ".join(valeurs) + " |")
    alertes = []
    if controle["references_inconnues"]:
        alertes.append("références inconnues : " + ", ".join(controle["references_inconnues"]))
    if controle["nombres_non_verifies"]:
        alertes.append("nombres écrits par l'IA au lieu d'être cités : " + ", ".join(controle["nombres_non_verifies"]))
    avertissement = "" if not alertes else "\n> **Attention**, à vérifier : " + " ; ".join(alertes) + ".\n"
    score_global = refs.get("SCORE_GLOBAL", {}).get("valeur", "non calculable")
    confiance = refs.get("CONFIANCE", {}).get("valeur", "—")
    return f"""# Rapport financier – {faits["entreprise"]}

**{r(rapport.titre)}**

Exercices analysés : {", ".join(map(str, exercices))}. Score global : {score_global}.
Recommandation du moteur : {m["recommandation"]}. Confidence Score : {confiance}.
{avertissement}
## Synthèse

{r(rapport.synthese)}

## Points forts

{chr(10).join(f"- **{r(p.titre)}** : {r(p.detail)}" for p in rapport.points_forts) or "- Aucun."}

## Points de vigilance

{chr(10).join(f"- **{r(p.titre)}** ({p.gravite}) : {r(p.detail)}" for p in rapport.points_de_vigilance) or "- Aucun."}

## Analyse par thème

{chr(10).join(f"### {t.theme} ({t.tendance}){chr(10)}{chr(10)}{r(t.analyse)}{chr(10)}" for t in rapport.analyse)}
## Chiffres clés

| | {" | ".join(map(str, exercices))} |
|---|{"---:|" * len(exercices)}
{chr(10).join(lignes)}

## Questions à poser au cédant

{liste(rapport.questions_cedant)}

## Documents à demander

{liste(rapport.documents_a_demander)}

## Prochaines actions

{liste(rapport.prochaines_actions)}

---
Texte rédigé par IA ({modele}) à partir des seuls calculs du moteur VALEXIA : chaque chiffre provient du moteur,
pas du modèle. Rapport version {VERSION}. Le détail des calculs et leur source dans la liasse sont dans l'interface.
"""
