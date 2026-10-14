"""Registre des ratios et des agrégats, et contexte d'évaluation traçant les données utilisées."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .fields import FIELDS
from .model import Datum, Unit


class MissingData(Exception):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


class NotSignificant(Exception):
    pass


@dataclass(frozen=True)
class Aggregate:
    key: str
    label: str
    formula: str
    version: str
    func: Callable[["Context"], float]


@dataclass(frozen=True)
class Ratio:
    id: str
    name: str
    family: str
    formula: str
    unit: Unit
    sense: str          # "up" : plus haut = mieux ; "down" : plus bas = mieux ; "neutral" : à interpréter
    priority: str       # P1 / P2 / P3
    source: str
    version: str
    func: Callable[["Context"], float]
    benchmark: str | None = None
    requested: bool = False   # demandé explicitement dans la fiche VALEXIA (SCRUM-55)


AGGREGATES: dict[str, Aggregate] = {}
RATIOS: dict[str, Ratio] = {}


def aggregate(key: str, label: str, formula: str, version: str = "1.0.0"):
    def deco(func):
        if key in AGGREGATES or key in FIELDS:
            raise ValueError(f"agrégat en double : {key}")
        AGGREGATES[key] = Aggregate(key, label, formula, version, func)
        return func
    return deco


def ratio(id: str, name: str, *, family: str, formula: str, unit: Unit, sense: str, priority: str,
          source: str, version: str = "1.0.0", benchmark: str | None = None, requested: bool = False):
    def deco(func):
        if id in RATIOS:
            raise ValueError(f"ratio en double : {id}")
        RATIOS[id] = Ratio(id, name, family, formula, unit, sense, priority, source, version, func,
                           benchmark, requested)
        return func
    return deco


class Context:
    """Accès aux données pendant un calcul : d["CA"], d["EBE"] (agrégat), d.param("TAUX_IS").

    Toute donnée lue est enregistrée dans `used`, ce qui donne la provenance de chaque ratio.
    Une donnée absente lève MissingData : le moteur ne remplace jamais une valeur manquante par 0.
    Un contexte neuf est créé pour chaque ratio : les agrégats sont recalculés (coût négligeable)
    afin que `used` liste toujours toutes les données sources.
    """

    def __init__(self, data: dict[str, Datum], params: dict[str, object]):
        self._data = data
        self._params = params
        self.used: set[str] = set()

    def __getitem__(self, key: str) -> float:
        if key in AGGREGATES:
            return AGGREGATES[key].func(self)
        datum = self._data.get(key)
        if datum is None or datum.value is None:
            raise MissingData(key)
        self.used.add(key)
        return float(datum.value)

    def param(self, key: str):
        value = self._params.get(key)
        if value is None:
            raise MissingData(key)
        self.used.add(key)
        return value


def div(num: float, den: float, what: str = "dénominateur") -> float:
    if den == 0:
        raise NotSignificant(f"{what} nul")
    return num / den


def positive(value: float, what: str) -> float:
    if value <= 0:
        raise NotSignificant(f"{what} ≤ 0")
    return value
