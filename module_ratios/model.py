"""Structures de données : valeurs sourcées, résultats de ratios, rapport."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Status(str, Enum):
    OK = "ok"
    MISSING = "missing"                  # une donnée d'entrée est absente
    NOT_SIGNIFICANT = "not_significant"  # calcul impossible ou trompeur (dénominateur nul, EBE négatif...)


class Unit(str, Enum):
    PCT = "pct"        # fraction : 0.05 = 5 %
    MULTIPLE = "x"
    DAYS = "days"
    EUR = "eur"
    MONTHS = "months"


@dataclass(frozen=True)
class Datum:
    """Une donnée d'entrée et sa provenance (exigence VALEXIA : traçabilité)."""

    value: float | None
    code: str | None = None       # code de ligne de la liasse, ex. "FL"
    document: str | None = None   # nom du fichier source
    page: int | None = None
    note: str | None = None       # ex. "valeur reprise de la plaquette"

    @classmethod
    def coerce(cls, raw: Any) -> "Datum":
        if isinstance(raw, Datum):
            return raw
        if isinstance(raw, dict):
            return cls(**{k: raw.get(k) for k in ("value", "code", "document", "page", "note")})
        return cls(value=raw)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class RatioResult:
    id: str
    name: str
    status: Status
    value: float | None
    unit: Unit
    version: str
    formula: str
    inputs: dict[str, dict] = field(default_factory=dict)
    message: str | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status.value
        d["unit"] = self.unit.value
        return d


@dataclass
class CheckResult:
    id: str
    description: str
    passed: bool | None   # None : contrôle impossible faute de données
    detail: str
    niveau: str = "error"  # "error" : extraction suspecte ; "warning" : à vérifier (peut avoir une explication)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Report:
    entity: str | None
    period_end: str | None
    engine_version: str
    ratios: list[RatioResult]
    checks: list[CheckResult]
    warnings: list[str]

    def get(self, ratio_id: str) -> RatioResult:
        for r in self.ratios:
            if r.id == ratio_id:
                return r
        raise KeyError(ratio_id)

    def to_dict(self) -> dict:
        return {
            "entity": self.entity,
            "period_end": self.period_end,
            "engine_version": self.engine_version,
            "summary": {s.value: sum(r.status is s for r in self.ratios) for s in Status},
            "warnings": self.warnings,
            "checks": [c.to_dict() for c in self.checks],
            "ratios": [r.to_dict() for r in self.ratios],
        }
