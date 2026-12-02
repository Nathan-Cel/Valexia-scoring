"""Score VALEXIA global : les scores annuels des 3 derniers exercices combinés en un seul (SCRUM-95)."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass

from . import config
from .score import _classe


@dataclass
class ScoreGlobal:
    score: float
    classe: str
    appreciation: str
    moyenne: float                  # moyenne pondérée (config.PONDERATION_EXERCICES)
    moyenne_variante: float         # même calcul avec config.PONDERATION_EXERCICES_VARIANTE
    exercices: list[int]            # exercices retenus, du plus ancien au plus récent
    poids: list[float]              # poids appliqués (somme = 1), dans le même ordre
    regle: str | None               # pourquoi le score est ramené à celui du dernier exercice

    def to_dict(self) -> dict:
        return asdict(self)


def _moyenne(points: list[tuple[int, float]], ponderation: Sequence[float]) -> tuple[float, list[float]]:
    """Moyenne pondérée selon l'ancienneté de chaque exercice (N, N-1, N-2) : un exercice manquant au milieu
    ne donne pas son poids au suivant."""
    dernier = points[-1][0]
    poids = [ponderation[dernier - ex] for ex, _ in points]
    total = sum(poids)
    return sum(p * s for p, (_, s) in zip(poids, points)) / total, [round(p / total, 3) for p in poids]


def score_global(serie: Sequence[tuple[int, float | None, bool]]) -> ScoreGlobal | None:
    """Score global à partir de [(exercice, score annuel, garde-fou déclenché)], du plus ancien au plus récent.

    Seuls les exercices des 3 dernières années ayant un score sont retenus. None si le dernier exercice n'a pas
    de score : une moyenne sans l'exercice le plus récent ne dit rien de la situation actuelle.
    """
    if not serie or serie[-1][1] is None:
        return None
    dernier_ex = serie[-1][0]
    n = len(config.PONDERATION_EXERCICES)
    points = [(ex, s) for ex, s, _ in serie if s is not None and dernier_ex - ex < n]
    moyenne, poids = _moyenne(points, config.PONDERATION_EXERCICES)
    variante, _ = _moyenne(points, config.PONDERATION_EXERCICES_VARIANTE)

    dernier = points[-1][1]
    regle = None
    if serie[-1][2]:
        regle = f"garde-fou déclenché sur {dernier_ex}"
    elif len(points) > 1 and points[-2][1] - dernier >= config.SEUIL_DEGRADATION:
        regle = f"score en baisse de {points[-2][1] - dernier:.1f} pts sur {dernier_ex}".replace(".", ",")
    score = min(moyenne, dernier) if regle else moyenne
    if regle and score == moyenne:
        regle = None   # la moyenne est déjà sous le dernier score : rien à corriger

    score = round(score, 1)
    classe, appreciation = _classe(score)
    return ScoreGlobal(score, classe, appreciation, round(moyenne, 1), round(variante, 1),
                       [ex for ex, _ in points], poids, regle)
