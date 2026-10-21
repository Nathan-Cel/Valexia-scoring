"""module_ratios – les 66 ratios financiers VALEXIA, une fonction par ratio.

Utilisation dans la pipeline :

    from module_ratios import calculer, calculer_tout, RATIOS

    data = {"CA": 1347936, "CA_N1": 1350052, ...}          # ou {"CA": {"value": ..., "code": "FL", ...}}
    r = calculer("R01.1", data)                              # un ratio
    r.status, r.value, r.message, r.inputs

    resultats = calculer_tout(data, params={"PRIX": 900_000})  # tous les ratios -> {id: RatioResult}

    data = donnees_depuis_liasse(bilan)                      # bilan = sortie de module_extraction.extract_bilan
    data = donnees_depuis_liasse(bilan, precedent=bilan_n1)  # + données N-1 lues sur la liasse précédente

Une donnée absente (clé manquante ou None) donne status="missing", jamais 0.
Une ligne vide de la liasse doit être transmise à 0.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from . import aggregates, ratios  # noqa: F401  (enregistre les agrégats et les ratios)
from .fields import DEFAULT_PARAMS, FIELDS
from .liasse import donnees_depuis_liasse, trouver_precedent
from .model import Datum, RatioResult, Status, Unit
from .registry import AGGREGATES, RATIOS, Context, MissingData, NotSignificant


def calculer(ratio_id: str, data: Mapping[str, Any], params: Mapping[str, Any] | None = None) -> RatioResult:
    """Calcule un ratio par son identifiant (ex. "R01.1")."""
    spec = RATIOS[ratio_id]
    datums = {k: Datum.coerce(v) for k, v in data.items()}
    merged = {**DEFAULT_PARAMS, **(params or {})}
    ctx = Context(datums, merged)
    status, value, message = Status.OK, None, None
    try:
        value = float(spec.func(ctx))
    except MissingData as e:
        status, message = Status.MISSING, f"donnée manquante : {e.key}"
    except NotSignificant as e:
        status, message = Status.NOT_SIGNIFICANT, f"non significatif : {e}"
    inputs = {k: datums[k].to_dict() if k in datums else {"value": merged.get(k), "note": "paramètre"}
              for k in sorted(ctx.used)}
    return RatioResult(spec.id, spec.name, status, value, spec.unit, spec.version, spec.formula, inputs, message)


def calculer_tout(data: Mapping[str, Any], params: Mapping[str, Any] | None = None) -> dict[str, RatioResult]:
    """Calcule les 66 ratios."""
    return {rid: calculer(rid, data, params) for rid in RATIOS}


def ratios_demandes() -> list[str]:
    """Ratios explicitement demandés dans la fiche VALEXIA (SCRUM-55)."""
    return [r.id for r in RATIOS.values() if r.requested]


__all__ = ["AGGREGATES", "DEFAULT_PARAMS", "FIELDS", "RATIOS", "Datum", "RatioResult", "Status", "Unit",
           "calculer", "calculer_tout", "donnees_depuis_liasse", "ratios_demandes",
           "trouver_precedent"]
