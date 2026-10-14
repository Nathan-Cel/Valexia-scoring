"""Outils d'actualisation (cours PGE3, session 5) : VAN, TRI, délai de récupération."""
from __future__ import annotations

from collections.abc import Sequence


def npv(rate: float, flows: Sequence[float]) -> float:
    """VAN de flux annuels ; flows[0] est le flux de l'année 0 (investissement, négatif)."""
    return sum(f / (1 + rate) ** t for t, f in enumerate(flows))


def irr(flows: Sequence[float], low: float = -0.99, high: float = 10.0, tol: float = 1e-10) -> float | None:
    """TRI par dichotomie (déterministe). None si la VAN ne change pas de signe sur [low, high]."""
    f_low, f_high = npv(low, flows), npv(high, flows)
    if f_low * f_high > 0:
        return None
    for _ in range(200):
        mid = (low + high) / 2
        f_mid = npv(mid, flows)
        if abs(f_mid) < tol:
            return mid
        if f_low * f_mid < 0:
            high = mid
        else:
            low, f_low = mid, f_mid
    return (low + high) / 2


def discounted_payback(rate: float, flows: Sequence[float]) -> float | None:
    """Délai de récupération actualisé en années (interpolation linéaire). None si jamais récupéré."""
    cumulative = 0.0
    for t, f in enumerate(flows):
        discounted = f / (1 + rate) ** t
        previous = cumulative
        cumulative += discounted
        if t > 0 and previous < 0 <= cumulative:
            return t - 1 + (-previous / discounted)
    return None
