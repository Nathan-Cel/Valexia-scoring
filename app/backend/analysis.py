"""Extraction tolérante d'un PDF et construction du tableau de bord d'une entreprise."""
from __future__ import annotations

import subprocess
from typing import Any

from module_extraction import extract as ex
from module_ratios import AGGREGATES, DEFAULT_PARAMS, FIELDS, RATIOS, calculer_tout, donnees_depuis_liasse
from module_ratios.glossaire import DEFINITIONS, FAMILLES, SEUILS, UNITES, apprecier
from module_ratios.liasse import _cloture_precedente
from module_ratios.model import Datum
from module_ratios.registry import Context, MissingData, NotSignificant
from module_controles import controler, derniers_exercices, verifier_exercices
from module_ratios import retraitements as rt
from module_score import calculer_score, config as score_config
from module_score.confiance import controles_depuis, evaluer_confiance
from module_score.pluriannuel import score_global
from module_score.tendance import tendance
from module_risques import detecter
from module_valorisation import financement, valorisation

# Paramètres saisis par l'utilisateur (absents des liasses)
USER_PARAMS = {
    "PRIX": "Prix d'acquisition",
    "WACC": "Coût du capital (WACC)",
    "FCF_PREV": "Free cash flows prévisionnels",
    # plan de financement de la reprise (SCRUM-106)
    "APPORT": "Apport du repreneur",
    "DETTE_ACQ": "Dette d'acquisition",
    "TAUX_DETTE": "Taux de la dette d'acquisition",
    "DUREE_DETTE": "Durée de la dette d'acquisition (années)",
    "CREDIT_VENDEUR": "Crédit vendeur",
    "DUREE_CV": "Durée du crédit vendeur (années)",
    "BESOIN_BFR": "BFR à financer à la reprise",
    "INVEST_REPRISE": "Investissements à financer à la reprise",
}
FINANCEMENT = ("APPORT", "DETTE_ACQ", "TAUX_DETTE", "DUREE_DETTE", "CREDIT_VENDEUR", "DUREE_CV", "BESOIN_BFR",
               "INVEST_REPRISE")
PARAM_LABELS = {
    **USER_PARAMS,
    "TAUX_IS": "Taux d'impôt sur les sociétés",
    "COEF_TVA": "Coefficient de TVA",
    "PART_FIXE_ACE": "Part fixe des charges externes",
    "JOURS": "Nombre de jours",
}
MAIN_FORMS = {2050: "bilan actif", 2051: "bilan passif", 2052: "compte de résultat", 2053: "compte de résultat (suite)"}


class ExtractionError(Exception):
    """Le PDF ne peut pas être exploité ; `message` est affiché tel quel à l'utilisateur."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def pdftotext_available() -> bool:
    try:
        subprocess.run(["pdftotext", "-v"], capture_output=True, check=False)
        return True
    except OSError:
        return False


def extraire(pdf_path: str, filename: str) -> tuple[dict, list[dict]]:
    """Liasse extraite d'un PDF et remarques non bloquantes. Lève ExtractionError si le PDF est inexploitable.

    Contrairement à extract_bilan, une annexe absente (2054, 2057, 2058-C, 2059-E) n'est pas bloquante :
    ses lignes sont transmises à None et seuls les ratios qui en dépendent sortent en "missing".
    """
    try:
        pages = ex.read_pages(pdf_path)
    except FileNotFoundError:
        raise ExtractionError("pdftotext_absent", "pdftotext est introuvable sur cette machine "
                              "(installer poppler-utils : sudo apt install poppler-utils).")
    except subprocess.CalledProcessError:
        raise ExtractionError("pdf_illisible", "PDF illisible : fichier corrompu ou protégé par mot de passe.")

    if not pages:
        raise ExtractionError("pdf_illisible", "PDF illisible : aucune page trouvée.")
    if not any(pages):
        raise ExtractionError("pdf_scanne", "PDF scanné : il ne contient aucun texte exploitable "
                              "(la reconnaissance de caractères n'est pas encore prise en charge).")

    text = " ".join(w[3] for words in pages for w in words)
    found = {}
    for form, label in MAIN_FORMS.items():
        try:
            found[form] = ex.find_form_page(pages, form)
        except ValueError:
            if "2033" in text:
                raise ExtractionError("regime_simplifie", "Liasse au régime simplifié (formulaires 2033) : "
                                      "seul le régime réel normal (2050 à 2053) est pris en charge.")
            raise ExtractionError("formulaire_absent", f"Formulaire DGFiP {form} ({label}) introuvable dans ce PDF : "
                                  "ce n'est pas une liasse fiscale complète.")

    try:
        bilan = {
            "fichier": filename,
            **ex.extract_metadata(found[2050]),
            "actif": ex.extract_actif(found[2050]),
            "passif": ex.extract_simple(found[2051], ex.PASSIF),
            "compte_resultat": {
                **ex.extract_simple(found[2052], ex.COMPTE_RESULTAT),
                **ex.extract_simple(found[2053], ex.COMPTE_RESULTAT_SUITE),
            },
        }
    except Exception:  # mise en page inattendue : repères du formulaire introuvables
        raise ExtractionError("mise_en_page", "Mise en page de la liasse non reconnue : "
                              "les repères du formulaire 2050 (entreprise, SIRET, colonne Net) sont introuvables.")

    if len(bilan["siret"]) != 14:
        raise ExtractionError("siret_absent", "SIRET introuvable sur le formulaire 2050 : "
                              "impossible de rattacher ce bilan à une entreprise.")
    if not bilan["date_cloture"]:
        raise ExtractionError("date_absente", "Date de clôture introuvable sur le formulaire 2050.")
    if not bilan["entreprise"]:
        bilan["entreprise"] = f"Entreprise {bilan['siret']}"

    notes, annexes = [], {}
    for form, codes in ex.ANNEXES.items():
        try:
            annexes.update(ex.extract_simple(ex.find_form_page(pages, form), codes))
        except Exception:
            annexes.update({code: {"label": label, "valeur": None} for code, label in codes.items()})
            labels = ", ".join(label.split(" - ")[0].lower() for label in codes.values())
            notes.append({"level": "warning", "code": "annexe_absente",
                          "message": f"Annexe {form} absente du PDF : {labels} non disponible(s)."})
    bilan["annexes"] = annexes
    ex.annotate_pages(bilan, ex.form_pages(pages))
    return bilan, notes


def ajouter_pages(bilan: dict, pdf_path: str) -> dict:
    """Retrouve la page de chaque formulaire d'un bilan déjà extrait (bilans importés avant la traçabilité)."""
    return ex.annotate_pages(bilan, ex.form_pages(ex.read_pages(pdf_path)))


# ---------------------------------------------------------------- tableau de bord
def _safe(ctx: Context, key: str) -> float | None:
    try:
        return ctx[key]
    except (MissingData, NotSignificant):
        return None


def _label(key: str) -> str:
    if key in FIELDS:
        return FIELDS[key].label
    if key in AGGREGATES:
        return AGGREGATES[key].label
    return PARAM_LABELS.get(key, key)


def _structure(bilan: dict) -> dict:
    a, p = bilan["actif"], bilan["passif"]
    net = lambda *codes: sum(a[c]["net"] for c in codes)  # noqa: E731
    val = lambda *codes: sum(p[c]["valeur"] for c in codes)  # noqa: E731
    stocks, treso = net("BL", "BN", "BP", "BR", "BT"), net("CD", "CF")
    total_actif, total_passif = a["CO"]["net"], p["EE"]["valeur"]
    dettes_fin = val("DS", "DT", "DU", "DV")
    actif = [
        ("Actif immobilisé", net("BJ")),
        ("Stocks", stocks),
        ("Créances", net("CJ") - stocks - treso),
        ("Trésorerie", treso),
    ]
    passif = [
        ("Capitaux propres", val("DL")),
        ("Provisions et autres fonds propres", val("DO", "DR")),
        ("Dettes financières", dettes_fin),
        ("Dettes d'exploitation et diverses", val("EC") - dettes_fin),
    ]
    actif.append(("Autres", total_actif - sum(v for _, v in actif)))
    passif.append(("Autres", total_passif - sum(v for _, v in passif)))

    def as_list(rows, total):
        # un écart d'arrondi de quelques euros ne mérite pas un segment « Autres »
        return [{"label": k, "value": v} for k, v in rows
                if v != 0 and not (k == "Autres" and abs(v) < 0.005 * abs(total))]

    return {"actif": as_list(actif, total_actif), "passif": as_list(passif, total_passif),
            "total_actif": total_actif, "total_passif": total_passif}


def _exercise_view(ex_row: dict, precedent: dict | None, params: dict, nb_exercices: int = 1) -> dict:
    bilan = ex_row["bilan"]
    data = donnees_depuis_liasse(bilan, precedent["bilan"] if precedent else None)
    # valeurs saisies à la main par l'utilisateur pour combler un manque, tracées comme telles
    # (seulement pour une donnée que l'extraction n'a pas fournie)
    overrides = {k: v for k, v in ex_row.get("overrides", {}).items()
                 if k in FIELDS and data.get(k, {}).get("value") is None}
    for key, value in overrides.items():
        data[key] = {"value": value, "code": None, "document": None, "note": "Saisi à la main"}
    merged = {**DEFAULT_PARAMS, **params}
    ctx = Context({k: Datum.coerce(v) for k, v in data.items()}, merged)
    resultats = calculer_tout(data, params)

    ratios, counts = {}, {"ok": 0, "missing": 0, "not_significant": 0}
    for rid, r in resultats.items():
        counts[r.status.value] += 1
        missing_key = r.message.removeprefix("donnée manquante : ") if r.status.value == "missing" else None
        ratios[rid] = {
            "status": r.status.value,
            "value": r.value,
            "message": r.message,
            "missing_key": missing_key,
            "missing_label": _label(missing_key) if missing_key else None,
            "saisissable": missing_key in USER_PARAMS or missing_key in FIELDS,
            "saisie": "parametre" if missing_key in USER_PARAMS else "donnee" if missing_key in FIELDS else None,
            "rating": apprecier(rid, RATIOS[rid].sense, r.value),
            "inputs": [{"key": k, "label": _label(k), **v} for k, v in r.inputs.items()],
            "version": r.version,
        }

    notes = list(ex_row["notes"])
    controles_conf = None   # extraction vide : le Confidence Score refait ses contrôles de base
    structure = _structure(bilan)
    if structure["total_actif"] == 0 and bilan["compte_resultat"]["FL"]["valeur"] == 0:
        notes.insert(0, {"level": "error", "code": "extraction_vide",
                         "message": "Aucun montant n'a été lu sur ce bilan : l'extraction a probablement échoué."})
    else:
        # contrôles comptables (SCRUM-92) : chaque incohérence est signalée, les erreurs en tête
        controles = controler(bilan, precedent["bilan"] if precedent else None)
        controles_conf = controles_depuis(controles)
        def note(c):
            conseil = ("Vérifier les montants dans l'onglet Liasse." if c.niveau == "error"
                       else "À vérifier : l'écart peut avoir une explication comptable.")
            return {"level": c.niveau, "code": f"controle_{c.id}",
                    "message": f"Contrôle comptable non vérifié : {c.description} ({c.detail}). {conseil}"}
        echecs = [c for c in controles if c.passed is False]
        notes[:0] = [note(c) for c in echecs if c.niveau == "error"]
        notes += [note(c) for c in echecs if c.niveau != "error"]
    if bilan["duree_mois"] is None:
        notes.append({"level": "warning", "code": "duree_inconnue",
                      "message": "Durée de l'exercice illisible : les ratios sont calculés pour 12 mois."})
    elif bilan["duree_mois"] != 12:
        notes.append({"level": "warning", "code": "duree",
                      "message": f"Exercice de {bilan['duree_mois']} mois : les ratios en jours et les croissances "
                                 "sont calculés comme pour 12 mois et sont donc faussés."})
    if precedent is None:
        n1 = sum(1 for r in ratios.values() if (r["missing_key"] or "").endswith("_N1"))
        notes.append({"level": "info", "code": "n1_absent",
                      "message": f"Bilan de l'exercice précédent (clôture {_cloture_precedente(bilan)}) non fourni : "
                                 f"{n1} ratios de variation ne sont pas calculables. Ajoutez-le pour les débloquer."})

    # valeur de chaque donnée, agrégat et paramètre, avec sa ligne de liasse : le glossaire cliquable les affiche
    values = {k: {"value": d.get("value"), "code": d.get("code"), "document": d.get("document"), "note": d.get("note")}
              for k, d in data.items()}
    for k, d in data.items():
        if d.get("page"):
            values[k]["page"] = d["page"]
            # les données *_N1 sont lues dans le PDF de l'exercice précédent
            values[k]["pdf_exercise"] = precedent["id"] if k.endswith("_N1") and precedent else ex_row["id"]
    values.update({k: {"value": _safe(ctx, k)} for k in AGGREGATES})
    values.update({k: {"value": v} for k, v in merged.items()})

    treso, cbc = _safe(ctx, "TRESO"), _safe(ctx, "CBC")
    return {
        "score": _avec_confiance(_score_view(resultats), data, bilan, nb_exercices, controles_conf),
        "id": ex_row["id"],
        "exercice": bilan["exercice"],
        "date_cloture": bilan["date_cloture"],
        "duree_mois": bilan["duree_mois"],
        "fichier": ex_row["filename"],
        "n1_id": precedent["id"] if precedent else None,
        "notes": notes,
        "counts": counts,
        "kpis": {
            "CA": _safe(ctx, "CA"),
            "EBE": _safe(ctx, "EBE"),
            "RN": _safe(ctx, "RN"),
            "TRESO_NETTE": None if treso is None or cbc is None else treso - cbc,
            "CP": _safe(ctx, "CP"),
            "CAF": _safe(ctx, "CAF"),
            "FCF": _safe(ctx, "FCF"),
            "DETTE_NETTE": _safe(ctx, "DETTE_NETTE"),
        },
        "sig": [
            {"key": key, "label": label, "value": _safe(ctx, key)}
            for key, label in (("CA", "Chiffre d'affaires"), ("VA", "Valeur ajoutée"),
                               ("EBE", "Excédent brut d'exploitation"), ("RE", "Résultat d'exploitation"),
                               ("RCAI", "Résultat courant avant impôts"), ("RN", "Résultat net"))
        ],
        "structure": structure,
        "ratios": ratios,
        "values": values,
        "overrides": overrides,
        "overrides_history": ex_row.get("history", []),
        "ebe": _ebe_view(ex_row.get("retraitements", []), ctx, merged),
        "pages": bilan.get("pages", {}),
        "limites": _limites(notes, counts, merged, params, overrides),
        "liasse": {k: bilan[k] for k in ("actif", "passif", "compte_resultat", "annexes")},
    }


def _limites(notes: list[dict], counts: dict, merged: dict, params: dict, overrides: dict) -> list[dict]:
    """Ce qui limite la portée de l'analyse de cet exercice, rassemblé en un seul endroit."""
    limites = [{"niveau": n["level"], "texte": n["message"]} for n in notes]
    if counts["missing"]:
        limites.append({"niveau": "info", "texte": f"{counts['missing']} ratio(s) non calculé(s) faute de donnée."})
    if counts["not_significant"]:
        limites.append({"niveau": "info", "texte": f"{counts['not_significant']} ratio(s) non significatif(s) "
                                                   "(dénominateur nul ou négatif)."})
    defauts = [f"{PARAM_LABELS.get(k, k)} = {str(v).replace('.', ',')}" for k, v in DEFAULT_PARAMS.items()
               if k not in USER_PARAMS and v is not None]
    if defauts:
        limites.append({"niveau": "info", "texte": "Hypothèses par défaut : " + " ; ".join(defauts) + "."})
    if overrides:
        limites.append({"niveau": "warning", "texte": f"{len(overrides)} valeur(s) saisie(s) à la main au lieu "
                                                      "d'être lues dans le PDF : " + ", ".join(_label(k) for k in overrides) + "."})
    if not params.get("PRIX"):
        limites.append({"niveau": "info", "texte": "Prix d'acquisition non saisi : pas de note de prix."})
    limites.append({"niveau": "info", "texte": f"Paramètres du score : version {score_config.VERSION}."})
    return limites


INDICATIF = " (indicatif : données incomplètes)"


def _avec_confiance(score: dict, data: dict, bilan: dict, nb_exercices: int, controles=None) -> dict:
    """Remplace l'ancien indice (simple complétude) par le Confidence Score à 4 dimensions."""
    conf = evaluer_confiance(score["confiance"], data, bilan, nb_exercices, controles=controles)
    reco = score["recommandation"].removesuffix(INDICATIF)
    indicatif = conf.score < score_config.SEUIL_CONFIANCE
    if conf.bloquants:
        reco = "Suspendue : " + conf.bloquants[0]
    elif indicatif and score["classe"] is not None:
        reco += INDICATIF
    return {**score, "completude": score["confiance"], "confiance": conf.score, "indicatif": indicatif,
            "recommandation": reco, "confiance_detail": conf.to_dict()}


def _ebe_view(retraitements: list[dict], ctx: Context, params: dict) -> dict:
    """EBE comptable, retraitements saisis, tableau de passage et ratios recalculés sur l'EBE retraité."""
    passage = rt.tableau_de_passage(_safe(ctx, "EBE"), retraitements)
    return {**passage, "retraitements": retraitements,
            "multiples": rt.multiples(passage["ebe_retraite"], _safe(ctx, "CA"), params.get("PRIX"), _safe(ctx, "DETTE_NETTE"))}


def _score_view(resultats: dict) -> dict:
    """VALEXIA score de l'exercice (module_score) : note, niveau, recommandation et note de chaque famille."""
    s = calculer_score(resultats)
    return {
        "score": s.score,
        "classe": s.classe,
        "appreciation": s.appreciation,
        "recommandation": s.recommandation,
        "confiance": s.confiance,
        "indicatif": s.indicatif,
        "score_avant_plafond": s.score_avant_plafond,
        "plafonds": s.plafonds_appliques,
        "note_prix": s.note_prix,
        "version": s.version,
        "familles": [{"id": f"R{f.numero:02d}", "nom": f.nom, "poids": f.poids, "note": f.note,
                      "ratios_notes": f.ratios_notes, "ratios_notables": f.ratios_notables} for f in s.familles],
        # notes des ratios P1 : l'Executive Summary en tire les forces et les risques
        "notes_p1": [{"id": n.id, "nom": n.nom, "famille": f"R{n.famille:02d}", "note": round(n.note, 1), "valeur": n.valeur}
                     for n in s.ratios if n.priorite == "P1" and n.note is not None
                     and n.famille != score_config.FAMILLE_PRIX],
    }


def catalog() -> list[dict]:
    return [
        {"id": r.id, "name": r.name, "family": r.family, "formula": r.formula, "unit": r.unit.value, "sense": r.sense,
         "priority": r.priority, "benchmark": r.benchmark, "source": r.source, "requested": r.requested,
         "famille": r.id.split(".")[0], "seuils": SEUILS.get(r.id)}
        for r in RATIOS.values()
    ]


def glossary() -> dict:
    """Définition de chaque donnée, agrégat, paramètre et ratio, et présentation des familles."""
    terms = {}
    for k, f in FIELDS.items():
        terms[k] = {"label": f.label, "kind": "donnee", "liasse": f.liasse, "unit": UNITES.get(k, "eur")}
    for k, a in AGGREGATES.items():
        terms[k] = {"label": a.label, "kind": "agregat", "formula": a.formula, "unit": UNITES.get(k, "eur")}
    for k, v in DEFAULT_PARAMS.items():
        terms[k] = {"label": PARAM_LABELS.get(k, k), "kind": "parametre", "unit": UNITES.get(k, "number"),
                    "saisissable": k in USER_PARAMS, "defaut": v}
    for r in RATIOS.values():
        terms[r.id] = {"label": r.name, "kind": "ratio", "formula": r.formula, "unit": r.unit.value}
    for k, t in terms.items():
        t["key"] = k
        t["definition"] = DEFINITIONS.get(k)
    families = [{"id": fid, "title": title, "question": question, "headline": headline,
                 "name": next(r.family for r in RATIOS.values() if r.id.startswith(fid + "."))}
                for fid, (title, question, headline) in FAMILLES.items()]
    return {"terms": terms, "families": families}


def company_view(company: dict, exercises: list[dict]) -> dict:
    params = {k: v for k, v in company["params"].items() if k in USER_PARAMS and v is not None}
    by_date = {e["date_cloture"]: e for e in exercises}
    # nombre d'exercices disponibles parmi les 3 dernières clôtures de chacun (actualité du Confidence Score) :
    # un exercice manquant au milieu de la série n'est pas compté ; exercises est trié par clôture
    bilans = [e["bilan"] for e in exercises]
    views = [_exercise_view(e, by_date.get(_cloture_precedente(e["bilan"])), params,
                            len(derniers_exercices(bilans[:i + 1]))) for i, e in enumerate(exercises)]
    # série des 3 derniers exercices (SCRUM-93) : manquants, même entreprise, comparables
    controles_serie = verifier_exercices(bilans) if bilans else []
    if views:
        # signalés sur le dernier exercice, celui qu'on regarde
        views[-1]["notes"][:0] = [{"level": c.niveau, "code": f"serie_{c.id}", "message": f"Série d'exercices : {c.detail}."}
                                  for c in controles_serie if c.passed is False]
    return {
        "id": company["id"],
        "name": company["name"],
        "siret": company["siret"],
        "params": {k: company["params"].get(k) for k in USER_PARAMS},
        "catalog": catalog(),
        "exercises": views,
        "resume": resume_executif(views, params, controles_serie),
        "controles_serie": [c.to_dict() for c in controles_serie],
        "ebe_normatif": (normatif := rt.ebe_normatif([(v["exercice"], v["ebe"]["ebe_retraite"]) for v in views])),
        "valorisation": _valorisation(views, params, normatif),
        "categories_retraitement": rt.CATEGORIES,
    }


# ---------------------------------------------------------------------------------------------------------------
# Executive Summary : la lecture en une page du dernier exercice, replacé dans ses années précédentes.
# Forces : règles provisoires ; tendance : module_score/tendance.py ; risques : module_risques (SCRUM-99).
# ---------------------------------------------------------------------------------------------------------------
FORCE_MIN, RISQUE_MAX = 70, 40

# famille en risque -> vérification à mener
VERIFICATIONS = {
    "R01": "Demander le détail du chiffre d'affaires par client et par activité, et le carnet de commandes.",
    "R02": "Analyser l'évolution des achats et des charges externes, poste par poste.",
    "R03": "Repérer les charges non récurrentes et préparer le retraitement de l'EBE.",
    "R04": "Vérifier la part des coûts fixes et ce qui peut être ajusté.",
    "R05": "Demander le tableau d'endettement et les échéanciers bancaires.",
    "R06": "Demander un plan de trésorerie sur les 12 prochains mois.",
    "R07": "Demander la balance âgée clients et fournisseurs.",
    "R08": "Vérifier les investissements à venir et la capacité de remboursement.",
    "R10": "Demander les relevés bancaires et l'état des concours à court terme.",
}


def _valorisation(views: list[dict], params: dict, normatif: dict | None) -> dict | None:
    """Valorisation et faisabilité du financement (SCRUM-106), sur le dernier exercice ; None sans prix."""
    if not views or not params.get("PRIX"):
        return None
    v = views[-1]
    ebe_normatif = normatif["moyenne_ponderee"] if normatif else None
    ebes = {"EBE comptable": v["kpis"]["EBE"], "EBE retraité": v["ebe"]["ebe_retraite"], "EBE normatif": ebe_normatif}
    sortie = valorisation(params["PRIX"], v["kpis"]["DETTE_NETTE"], ebes, params.get("WACC"), params.get("FCF_PREV"))
    if params.get("APPORT") is not None or params.get("DETTE_ACQ") is not None:
        p = {k: params.get(k) for k in FINANCEMENT}
        sortie["financement"] = financement(
            params["PRIX"], p["APPORT"] or 0, p["DETTE_ACQ"] or 0, p["TAUX_DETTE"] or 0, int(p["DUREE_DETTE"] or 7),
            p["CREDIT_VENDEUR"] or 0, int(p["DUREE_CV"] or 1), p["BESOIN_BFR"] or 0, p["INVEST_REPRISE"] or 0,
            ebe_normatif, v["values"].get("DOT_AM", {}).get("value") or 0, DEFAULT_PARAMS["TAUX_IS"])
    return sortie


def _trois_ans(views: list[dict]) -> list[dict]:
    """Les exercices des 3 dernières années, du plus ancien au plus récent."""
    dernier = views[-1]["exercice"]
    return [v for v in views if v["exercice"] is not None and dernier is not None and dernier - v["exercice"] < 3]


def _tendance(views: list[dict]) -> dict | None:
    """Trend Indicator (SCRUM-98)."""
    serie = [{"exercice": v["exercice"], "score": v["score"]["score"], "plafonds": v["score"]["plafonds"],
              "indicateurs": {**v["kpis"],
                              # sans retraitement validé, l'EBE retraité répète l'EBE comptable : compté une fois
                              "EBE_RETRAITE": v["ebe"]["ebe_retraite"] if v["ebe"]["lignes"] else None,
                              "BFR_EXP": v["values"].get("BFR_EXP", {}).get("value")}}
             for v in _trois_ans(views)]
    return tendance(serie)


def _alertes(views: list[dict]) -> list[dict]:
    """Alertes du Risk Engine (SCRUM-99), de la plus grave à la moins grave."""
    serie = [{"exercice": v["exercice"], "valeurs": {**v["kpis"], **{rid: r["value"] for rid, r in v["ratios"].items()}}}
             for v in _trois_ans(views)]
    return [a.to_dict() for a in detecter(serie)]


def _score_global(views: list[dict]) -> dict | None:
    """Score global sur les 3 derniers exercices (SCRUM-95)."""
    g = score_global([(v["exercice"], v["score"]["score"], bool(v["score"]["plafonds"]))
                      for v in views if v["exercice"] is not None])
    return g.to_dict() if g else None


def resume_executif(views: list[dict], params: dict, controles_serie: list | None = None) -> dict | None:
    if not views:
        return None
    dernier = views[-1]
    notes = sorted(dernier["score"]["notes_p1"], key=lambda n: n["note"])
    forces = [n for n in reversed(notes) if n["note"] >= FORCE_MIN][:3]
    alertes = _alertes(views)
    risques = [{"type": "alerte", **a} for a in alertes]
    risques += [{"type": "ratio", **n} for n in notes if n["note"] <= RISQUE_MAX][:max(0, 3 - len(risques))]

    verifs = [{"texte": t, "source": "risque"} for t in dict.fromkeys(a["verification"] for a in alertes)]
    for fam in dict.fromkeys(r["famille"] for r in risques if r["type"] == "ratio"):
        if fam in VERIFICATIONS and all(v["texte"] != VERIFICATIONS[fam] for v in verifs):
            verifs.append({"texte": VERIFICATIONS[fam], "source": fam})
    # série des 3 derniers exercices (SCRUM-93) : une vérification par problème trouvé
    serie = {c.id: c for c in controles_serie or []}
    if (c := serie.get("exercices_presents")) and c.passed is False:
        verifs.append({"texte": f"Obtenir les liasses manquantes : {c.detail}.", "source": "donnees"})
    if (c := serie.get("meme_entreprise")) and c.passed is False:
        verifs.append({"texte": f"Retirer les liasses d'une autre entreprise : {c.detail}.", "source": "donnees"})
    if (c := serie.get("duree_12_mois")) and c.passed is False:
        verifs.append({"texte": f"Ramener les montants sur 12 mois avant de comparer ({c.detail}).", "source": "donnees"})
    if (c := serie.get("meme_date_cloture")) and c.passed is False:
        verifs.append({"texte": f"Tenir compte du {c.detail} : les exercices ne couvrent pas les mêmes mois.",
                       "source": "donnees"})
    if (c := serie.get("meme_regime")) and c.passed is False:
        verifs.append({"texte": f"Comparer avec prudence : {c.detail}.", "source": "donnees"})
    if "PRIX" not in params:
        verifs.append({"texte": "Saisir le prix demandé (onglet Hypothèses) pour obtenir la note de prix.",
                       "source": "parametre"})

    return {
        "exercice": dernier["exercice"],
        "nb_exercices": len(views),
        "scores": [{"exercice": v["exercice"], "score": v["score"]["score"], "classe": v["score"]["classe"]} for v in views],
        "score_global": _score_global(views),
        "tendance": _tendance(views),
        "confiance": dernier["score"]["confiance"],
        "indicatif": dernier["score"]["indicatif"],
        "forces": forces,
        "risques": risques,
        "verifications": verifs,
        "seuils": {"force": FORCE_MIN, "risque": RISQUE_MAX},
    }


FORMATS = {"pct": "{:.1%}", "x": "{:.2f} x", "days": "{:.0f} j", "eur": "{:,.0f} €", "months": "{:.1f} mois"}


def csv_rows(view: dict[str, Any], exercise: dict) -> list[dict]:
    rows = []
    for meta in view["catalog"]:
        r = exercise["ratios"][meta["id"]]
        rows.append({
            "entreprise": view["name"], "siret": view["siret"], "exercice": exercise["exercice"],
            "n1_disponible": exercise["n1_id"] is not None, "id": meta["id"], "famille": meta["family"],
            "ratio": meta["name"], "valeur": r["value"],
            "affichage": FORMATS[meta["unit"]].format(r["value"]) if r["value"] is not None else None,
            "unite": meta["unit"], "status": r["status"], "priorite": meta["priority"],
            "version_formule": r["version"], "version_score": exercise["score"]["version"],
            "demande_valexia": meta["requested"], "formule": meta["formula"], "message": r["message"],
        })
    return rows
