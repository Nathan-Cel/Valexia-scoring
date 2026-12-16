"""API locale VALEXIA.

Lancement : app/run.sh (ou `uvicorn app.backend.main:app` depuis la racine du dépôt).
"""
from __future__ import annotations

import csv
import io
import logging
import math
import subprocess
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from module_ratios import FIELDS  # noqa: E402

from . import analysis, highlight, locate, store  # noqa: E402

log = logging.getLogger("valexia")
MAX_PDF_BYTES = 30 * 1024 * 1024
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.init()
    _backfill_pages()
    yield


def _backfill_pages() -> None:
    """Ajoute le numéro de page aux bilans importés avant la traçabilité, à partir des PDF stockés."""
    for row in store.exercises_without_pages():
        path = store.PDF_DIR / row["pdf_file"]
        if not path.is_file():
            continue
        try:
            store.set_bilan(row["id"], analysis.ajouter_pages(row["bilan"], str(path)))
        except Exception:  # PDF illisible ou pdftotext absent : la page restera inconnue
            log.warning("Pages introuvables pour l'exercice %s", row["id"], exc_info=True)


app = FastAPI(title="VALEXIA", lifespan=lifespan)

HOTES_LOCAUX = {"localhost", "127.0.0.1", "[::1]"}


@app.middleware("http")
async def origine_locale(request: Request, call_next):
    """Refuse les modifications venues d'une autre page web : un site ouvert dans le navigateur peut envoyer un POST
    à localhost (dépôt de fichiers, rapport IA payant) sans que le navigateur ne le bloque."""
    origine = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origine is not None:
        hote = urlsplit(origine).hostname
        if hote is None or (hote if ":" not in hote else f"[{hote}]") not in HOTES_LOCAUX:
            return JSONResponse({"detail": "Requête refusée : elle ne vient pas de l'interface VALEXIA."},
                                status_code=403)
    return await call_next(request)


@app.exception_handler(Exception)
async def unexpected_error(_: Request, exc: Exception):
    log.exception("Erreur inattendue", exc_info=exc)
    return JSONResponse({"detail": "Erreur interne du serveur. Consultez le terminal pour le détail."}, status_code=500)


def _company_or_404(company_id: int) -> dict:
    company = store.get_company(company_id)
    if company is None:
        raise HTTPException(404, "Cette entreprise n'existe plus.")
    return company


def _nom_fichier(nom: str) -> str:
    """Nom d'entreprise utilisable dans un nom de fichier téléchargé (lettres, chiffres, - et _)."""
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in nom)


def _view(company_id: int) -> dict:
    exercises = store.list_exercises(company_id)
    for e in exercises:
        e["history"] = store.overrides_history(e["id"])
        e["retraitements"] = store.list_retraitements(e["id"])
    return analysis.company_view(_company_or_404(company_id), exercises)


@app.get("/api/health")
def health():
    return {"ok": True, "pdftotext": analysis.pdftotext_available()}


@app.get("/api/glossaire")
def glossaire():
    return analysis.glossary()


@app.get("/api/companies")
def companies():
    return store.list_companies()


@app.get("/api/companies/{company_id}")
def company(company_id: int):
    return _view(company_id)


# ---------------------------------------------------------------- dépôt de PDF
def _import_pdf(upload: UploadFile, company_id: int | None, replace: bool) -> dict:
    filename = Path(upload.filename or "document.pdf").name
    result = {"filename": filename}

    def error(code: str, message: str, **extra) -> dict:
        return {**result, "status": "error", "code": code, "message": message, **extra}

    content = upload.file.read(MAX_PDF_BYTES + 1)
    if not content:
        return error("vide", "Fichier vide.")
    if len(content) > MAX_PDF_BYTES:
        return error("trop_gros", f"Fichier trop volumineux (plus de {MAX_PDF_BYTES // 2**20} Mo).")
    if b"%PDF-" not in content[:1024]:
        return error("pas_pdf", "Ce fichier n'est pas un PDF.")

    pdf_file = f"{uuid.uuid4().hex}.pdf"
    path = store.PDF_DIR / pdf_file
    path.write_bytes(content)
    keep = False
    try:
        try:
            bilan, notes = analysis.extraire(str(path), filename)
        except analysis.ExtractionError as e:
            return error(e.code, e.message)

        result.update(entreprise=bilan["entreprise"], siret=bilan["siret"], exercice=bilan["exercice"])
        if company_id is not None:
            target = store.get_company(company_id)
            if target is None:
                return error("entreprise_absente", "Cette entreprise n'existe plus.")
            # même entreprise = même SIREN ; le SIRET (établissement du siège) peut changer d'une année à l'autre
            if target["siret"][:9] != bilan["siret"][:9]:
                return error("siret_different",
                             f"Ce bilan appartient à {bilan['entreprise']} (SIREN {bilan['siret'][:9]}), "
                             f"pas à {target['name']} (SIREN {target['siret'][:9]}).")
        else:
            target = store.find_company_by_siret(bilan["siret"]) or store.find_company_by_siren(bilan["siret"])

        existing = store.find_exercise(target["id"], bilan["date_cloture"]) if target else None
        if existing and not replace:
            return {**result, "status": "doublon", "company_id": target["id"],
                    "message": f"L'exercice {bilan['exercice']} (clôture {bilan['date_cloture']}) existe déjà "
                               f"pour {target['name']} (fichier « {existing['filename']} »)."}

        target_id = target["id"] if target else store.create_company(bilan["siret"], bilan["entreprise"])
        if existing:
            store.remove_exercise(existing["id"])
        store.add_exercise(target_id, bilan, filename, pdf_file, notes)
        keep = True
        return {**result, "status": "ok", "company_id": target_id, "created": target is None,
                "replaced": existing is not None, "notes": notes}
    finally:
        if not keep:
            path.unlink(missing_ok=True)


@app.post("/api/upload")
def upload(files: list[UploadFile] = File(...), company_id: int | None = Form(None), replace: bool = Form(False)):
    """Importe des PDF. Sans company_id, chaque bilan est rattaché à son entreprise par SIRET (créée au besoin)."""
    results = []
    for f in files:
        try:
            results.append(_import_pdf(f, company_id, replace))
        except Exception:  # un fichier en échec ne doit pas bloquer les autres
            log.exception("Import de %s", f.filename)
            results.append({"filename": f.filename, "status": "error", "code": "interne",
                            "message": "Erreur inattendue pendant l'analyse de ce fichier."})
    return {"results": results}


# ---------------------------------------------------------------- modification
class ParamsIn(BaseModel):
    PRIX: float | None = None
    WACC: float | None = None
    FCF_PREV: list[float] | None = None
    APPORT: float | None = None
    DETTE_ACQ: float | None = None
    TAUX_DETTE: float | None = None
    DUREE_DETTE: int | None = None
    CREDIT_VENDEUR: float | None = None
    DUREE_CV: int | None = None
    BESOIN_BFR: float | None = None
    INVEST_REPRISE: float | None = None


class CompanyPatch(BaseModel):
    name: str | None = None
    params: ParamsIn | None = None


@app.patch("/api/companies/{company_id}")
def patch_company(company_id: int, body: CompanyPatch):
    _company_or_404(company_id)
    name = None
    if body.name is not None:
        name = body.name.strip()
        if not 1 <= len(name) <= 120:
            raise HTTPException(422, "Le nom doit contenir entre 1 et 120 caractères.")
    params = None
    if body.params is not None:
        p = body.params
        montants = (p.APPORT, p.DETTE_ACQ, p.CREDIT_VENDEUR, p.BESOIN_BFR, p.INVEST_REPRISE)
        numbers = [x for x in (p.PRIX, p.WACC, p.TAUX_DETTE, *montants, *(p.FCF_PREV or [])) if x is not None]
        if not all(math.isfinite(x) for x in numbers):
            raise HTTPException(422, "Valeur numérique invalide.")
        if p.PRIX is not None and p.PRIX <= 0:
            raise HTTPException(422, "Le prix d'acquisition doit être strictement positif.")
        if p.WACC is not None and not 0 < p.WACC < 1:
            raise HTTPException(422, "Le WACC doit être compris entre 0 % et 100 % (exclus).")
        if p.FCF_PREV is not None and not 1 <= len(p.FCF_PREV) <= 30:
            raise HTTPException(422, "Saisir entre 1 et 30 années de free cash flows prévisionnels.")
        if any(x is not None and x < 0 for x in montants):
            raise HTTPException(422, "Les montants du plan de financement ne peuvent pas être négatifs.")
        if p.TAUX_DETTE is not None and not 0 <= p.TAUX_DETTE < 1:
            raise HTTPException(422, "Le taux de la dette doit être compris entre 0 % et 100 %.")
        if any(d is not None and not 1 <= d <= 30 for d in (p.DUREE_DETTE, p.DUREE_CV)):
            raise HTTPException(422, "Les durées d'emprunt doivent être comprises entre 1 et 30 ans.")
        params = p.model_dump()
    store.update_company(company_id, name, params)
    return _view(company_id)


@app.delete("/api/companies/{company_id}")
def delete_company(company_id: int):
    if not store.set_company_deleted(company_id, True):
        raise HTTPException(404, "Cette entreprise n'existe plus.")
    return {"ok": True}


@app.post("/api/companies/{company_id}/restore")
def restore_company(company_id: int):
    if not store.set_company_deleted(company_id, False):
        raise HTTPException(409, "Cette entreprise ne peut plus être restaurée.")
    return {"ok": True}


@app.delete("/api/exercises/{exercise_id}")
def delete_exercise(exercise_id: int):
    if not store.set_exercise_deleted(exercise_id, True):
        raise HTTPException(404, "Cet exercice n'existe plus.")
    return {"ok": True}


@app.post("/api/exercises/{exercise_id}/restore")
def restore_exercise(exercise_id: int):
    row = store.get_exercise(exercise_id, include_deleted=True)
    if row is None or not row["deleted_at"] or store.get_company(row["company_id"]) is None:
        raise HTTPException(409, "Cet exercice ne peut plus être restauré.")
    if store.find_exercise(row["company_id"], row["date_cloture"]):
        raise HTTPException(409, "Un bilan du même exercice a été importé entre-temps.")
    store.set_exercise_deleted(exercise_id, False)
    return {"ok": True}


# ---------------------------------------------------------------- données manquantes
@app.get("/api/exercises/{exercise_id}/locate")
def locate_value(exercise_id: int, key: str):
    """Passages du PDF où la donnée `key` se trouve le plus probablement (distance de Levenshtein)."""
    row = store.get_exercise(exercise_id)
    if row is None:
        raise HTTPException(404, "Cet exercice n'existe plus.")
    if key not in FIELDS and key not in analysis.USER_PARAMS:
        raise HTTPException(422, f"Donnée inconnue : {key}")
    path = store.PDF_DIR / row["pdf_file"]
    if not path.is_file():
        raise HTTPException(404, "Le PDF de cet exercice est introuvable sur le disque.")
    try:
        return {**locate.localiser(str(path), key), "fichier": row["filename"]}
    except FileNotFoundError:
        raise HTTPException(503, "pdftotext est introuvable (sudo apt install poppler-utils).")
    except subprocess.CalledProcessError:
        raise HTTPException(422, "Ce PDF ne peut plus être lu (fichier corrompu).")


class OverrideIn(BaseModel):
    key: str
    value: float | None = None  # None : retirer la valeur saisie
    motif: str | None = None    # pourquoi la valeur a été saisie ou modifiée (historique)


@app.patch("/api/exercises/{exercise_id}/overrides")
def set_override(exercise_id: int, body: OverrideIn):
    """Enregistre (ou retire) une valeur saisie à la main pour une donnée absente de l'extraction."""
    row = store.get_exercise(exercise_id)
    if row is None or store.get_company(row["company_id"]) is None:
        raise HTTPException(404, "Cet exercice n'existe plus.")
    if body.key not in FIELDS:
        raise HTTPException(422, f"Donnée inconnue : {body.key}")
    overrides = dict(row["overrides"])
    if body.value is None:
        overrides.pop(body.key, None)
    else:
        if not math.isfinite(body.value) or abs(body.value) > 1e13:
            raise HTTPException(422, "Valeur numérique invalide.")
        if body.key == "EFF" and body.value <= 0:
            raise HTTPException(422, "L'effectif doit être strictement positif.")
        overrides[body.key] = body.value
    ancienne = row["overrides"].get(body.key)
    if ancienne != body.value:
        motif = (body.motif or "").strip()[:300] or None
        store.set_overrides(exercise_id, overrides,
                            {"key": body.key, "ancienne": ancienne, "nouvelle": body.value, "motif": motif})
    return _view(row["company_id"])


# ---------------------------------------------------------------- retraitements de l'EBE
class RetraitementIn(BaseModel):
    categorie: str | None = None
    libelle: str | None = None
    montant: float | None = None
    source: str | None = None
    justification: str | None = None
    statut: str | None = None


def _check_retraitement(body: RetraitementIn, creation: bool) -> dict:
    values = body.model_dump(exclude_none=True)
    if creation:
        missing = [k for k in ("categorie", "libelle", "montant") if k not in values]
        if missing:
            raise HTTPException(422, "Champs obligatoires : catégorie, libellé et montant.")
    if "categorie" in values and values["categorie"] not in analysis.rt.CATEGORIES:
        raise HTTPException(422, f"Catégorie inconnue : {values['categorie']}")
    if "statut" in values and values["statut"] not in analysis.rt.STATUTS:
        raise HTTPException(422, f"Statut inconnu : {values['statut']}")
    if "montant" in values and (not math.isfinite(values["montant"]) or abs(values["montant"]) > 1e12):
        raise HTTPException(422, "Montant invalide.")
    for k in ("libelle", "source", "justification"):
        if k in values:
            values[k] = values[k].strip()[:500]
    if creation and not values["libelle"]:
        raise HTTPException(422, "Le libellé est obligatoire.")
    return values


@app.post("/api/exercises/{exercise_id}/retraitements")
def add_retraitement(exercise_id: int, body: RetraitementIn):
    row = store.get_exercise(exercise_id)
    if row is None:
        raise HTTPException(404, "Cet exercice n'existe plus.")
    store.add_retraitement(exercise_id, _check_retraitement(body, creation=True))
    return _view(row["company_id"])


def _retraitement_company(retraitement_id: int) -> int:
    r = store.get_retraitement(retraitement_id)
    row = store.get_exercise(r["exercise_id"]) if r else None
    if row is None:
        raise HTTPException(404, "Ce retraitement n'existe plus.")
    return row["company_id"]


@app.patch("/api/retraitements/{retraitement_id}")
def patch_retraitement(retraitement_id: int, body: RetraitementIn):
    company_id = _retraitement_company(retraitement_id)
    store.update_retraitement(retraitement_id, _check_retraitement(body, creation=False))
    return _view(company_id)


@app.delete("/api/retraitements/{retraitement_id}")
def delete_retraitement(retraitement_id: int):
    company_id = _retraitement_company(retraitement_id)
    store.delete_retraitement(retraitement_id)
    return _view(company_id)


# ---------------------------------------------------------------- donnée surlignée dans le PDF
def _exercise_pdf(exercise_id: int) -> tuple[dict, str]:
    row = store.get_exercise(exercise_id)
    if row is None:
        raise HTTPException(404, "Cet exercice n'existe plus.")
    try:
        return row, highlight.pdf_path(store.PDF_DIR, row["pdf_file"])
    except highlight.HighlightError as exc:
        raise HTTPException(404, str(exc))


@app.get("/api/exercises/{exercise_id}/highlight")
def highlight_value(exercise_id: int, key: str | None = None, section: str | None = None, code: str | None = None,
                    column: str | None = None):
    """Page du PDF où se lit une donnée (ou une ligne de liasse) et rectangles à surligner."""
    row, path = _exercise_pdf(exercise_id)
    try:
        return {**highlight.surligner(path, row["bilan"], key=key, section=section, code=code, column=column),
                "fichier": row["filename"], "exercice": row["bilan"].get("exercice")}
    except highlight.HighlightError as exc:
        raise HTTPException(422, str(exc))
    except FileNotFoundError:
        raise HTTPException(503, "pdftotext est introuvable (sudo apt install poppler-utils).")
    except subprocess.CalledProcessError:
        raise HTTPException(422, "Ce PDF ne peut plus être lu (fichier corrompu).")


@app.get("/api/exercises/{exercise_id}/pages/{page}.png")
def page_image(exercise_id: int, page: int):
    _, path = _exercise_pdf(exercise_id)
    try:
        png = highlight.rendre_page(path, page)
    except (FileNotFoundError, subprocess.CalledProcessError):
        raise HTTPException(422, "Impossible d'afficher cette page.")
    if not png:
        raise HTTPException(404, "Page introuvable.")
    return Response(png, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


# ---------------------------------------------------------------- fichiers
@app.get("/api/exercises/{exercise_id}/pdf")
def exercise_pdf(exercise_id: int):
    row = store.get_exercise(exercise_id)
    path = store.PDF_DIR / row["pdf_file"] if row else None
    if path is None or not path.is_file():
        raise HTTPException(404, "PDF introuvable.")
    return FileResponse(path, media_type="application/pdf", filename=row["filename"], content_disposition_type="inline")


@app.get("/api/companies/{company_id}/export.csv")
def export_csv(company_id: int, exercise_id: int | None = None):
    view = _view(company_id)
    exercises = [e for e in view["exercises"] if exercise_id in (None, e["id"])]
    if not exercises:
        raise HTTPException(404, "Aucun exercice à exporter.")
    rows = [row for e in exercises for row in analysis.csv_rows(view, e)]
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    suffix = exercises[0]["exercice"] if exercise_id else "tous_exercices"
    safe = _nom_fichier(view["name"])
    return Response("﻿" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="ratios_{safe}_{suffix}.csv"'})


@app.post("/api/companies/{company_id}/rapport")
def rapport(company_id: int):
    """Rapport financier utilisateur rédigé par IA à partir des calculs vérifiés (SCRUM-100).

    Le texte cite les chiffres par référence ({{CA_2025}}) : l'interface les rend cliquables jusqu'à leur source.
    Fournisseur au choix (API compatible OpenAI) : VALEXIA_LLM_MODEL et VALEXIA_LLM_API_KEY, voir module_rapport.
    """
    from datetime import datetime

    import openai

    import module_rapport

    view = _view(company_id)
    if not view["exercises"]:
        raise HTTPException(404, "Aucun exercice à analyser.")
    try:
        config = module_rapport.config_llm()
    except module_rapport.ConfigurationIA as e:
        raise HTTPException(503, f"Rapport IA indisponible : {e}.")
    refs = module_rapport.references_depuis_vue(view)
    faits = module_rapport.faits_depuis_vue(view, refs)
    try:
        texte = module_rapport.generer(faits, config=config)
    except openai.AuthenticationError:
        raise HTTPException(503, f"Clé API refusée par {config.fournisseur} : vérifier VALEXIA_LLM_API_KEY.")
    except openai.NotFoundError:
        raise HTTPException(503, f"Modèle « {config.modele} » introuvable chez {config.fournisseur} : "
                                 "vérifier VALEXIA_LLM_MODEL.")
    except openai.RateLimitError:
        raise HTTPException(429, f"Limite d'utilisation atteinte chez {config.fournisseur} (demandes ou jetons par minute, "
                                 "ou crédit épuisé) : attendre une minute puis réessayer.")
    except openai.BadRequestError as e:
        raise HTTPException(502, f"Requête refusée par {config.fournisseur} : {str(e.message)[:300]}")
    except openai.APIStatusError as e:
        if e.status_code == 413:   # Groq : la demande dépasse ce qu'il reste de jetons pour la minute en cours
            raise HTTPException(429, f"Demande trop volumineuse pour la limite de jetons par minute de votre compte "
                                     f"{config.fournisseur} : attendre une minute puis réessayer.")
        raise HTTPException(502, f"Le service IA a répondu par une erreur ({e.status_code}) : {str(e.message)[:200]}")
    except openai.APIConnectionError:
        raise HTTPException(503, f"Service IA injoignable ({config.base_url}) : vérifier la connexion.")
    except RuntimeError as e:
        raise HTTPException(502, str(e))
    controle = module_rapport.verifier(texte, faits, refs)
    safe = _nom_fichier(view["name"])
    return {
        "rapport": texte.model_dump(),
        "references": refs,
        "controle": controle,
        "entreprise": view["name"],
        "exercices": faits["exercices_analyses"],
        "recommandation": faits["moteur"]["recommandation"],
        "modele": config.libelle,
        "genere_le": datetime.now().isoformat(timespec="minutes"),
        "markdown": module_rapport.markdown(faits, texte, controle, refs, config.libelle),
        "filename": f"rapport_{safe}.md",
    }


class RapportPdf(BaseModel):
    """Rapport déjà rédigé (réponse de /rapport), à mettre en page : pas de nouvel appel au modèle."""
    rapport: dict
    modele: str = "modèle de langage"
    genere_le: str | None = None


@app.post("/api/companies/{company_id}/rapport/pdf")
def rapport_pdf(company_id: int, body: RapportPdf):
    """Le rapport IA en PDF. Les chiffres sont repris du moteur (pas du navigateur) et renvoient à leur source."""
    from pydantic import ValidationError

    import module_rapport
    from module_rapport.pdf import pdf

    view = _view(company_id)
    if not view["exercises"]:
        raise HTTPException(404, "Aucun exercice à analyser.")
    try:
        texte = module_rapport.Rapport.model_validate(body.rapport)
    except ValidationError:
        raise HTTPException(422, "Rapport invalide : le régénérer avant de l'exporter.")
    refs = module_rapport.references_depuis_vue(view)
    faits = module_rapport.faits_depuis_vue(view, refs)
    octets = pdf(faits, texte, module_rapport.verifier(texte, faits, refs), refs, analysis.glossary(),
                 {e["id"]: e["fichier"] for e in view["exercises"]}, body.modele, body.genere_le)
    safe = _nom_fichier(view["name"])
    return Response(octets, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="rapport_{safe}.pdf"'})


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PATCH", "DELETE"])
def api_not_found(path: str):
    raise HTTPException(404, f"Route inconnue : /api/{path}")


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
