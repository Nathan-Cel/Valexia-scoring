"""Trend Indicator (SCRUM-98) : sens d'évolution de l'entreprise sur ses derniers exercices, sur 5 niveaux.

Le niveau combine deux signaux, chacun ramené entre -1 et +1, à parts égales :
  - l'évolution du VALEXIA score entre N-1 et N (±SCORE_FORT points = ±1) ;
  - le solde des indicateurs connus sur les deux exercices : part de ceux qui s'améliorent moins part de ceux
    qui se dégradent.
Les ruptures récentes sont listées à part : un passage en négatif, une forte dégradation après une année
sans dégradation, un garde-fou nouvellement déclenché.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

# indicateur -> (libellé, plus élevé = mieux)
INDICATEURS = {
    "CA": ("Chiffre d'affaires", True),
    "EBE": ("EBE comptable", True),
    "EBE_RETRAITE": ("EBE retraité", True),
    "CAF": ("CAF", True),
    "FCF": ("Free cash flow", True),
    "TRESO_NETTE": ("Trésorerie nette", True),
    "DETTE_NETTE": ("Dette nette", False),
    "BFR_EXP": ("BFR d'exploitation", False),
}
# indicateurs dont le passage sous zéro est une rupture
SIGNE = ("EBE", "EBE_RETRAITE", "CAF", "FCF", "TRESO_NETTE")

VARIATION_MIN = 0.02      # variation relative sous laquelle un indicateur est jugé stable
VARIATION_FORTE = 0.20    # variation relative défavorable jugée forte (rupture)
SCORE_FORT = 10           # écart de score (points) qui compte pour ±1
# (minimum du signal combiné, niveau), du meilleur au moins bon
NIVEAUX = [(0.5, "amelioration_forte"), (0.15, "amelioration"), (-0.15, "stable"), (-0.5, "degradation"),
           (-1.0, "degradation_forte")]


def _sens(avant: float | None, apres: float | None, up: bool) -> int:
    """+1 amélioration, -1 dégradation, 0 stable ou inconnu."""
    if avant is None or apres is None or abs(apres - avant) < VARIATION_MIN * max(abs(avant), 1):
        return 0
    return 1 if (apres > avant) == up else -1


def _forte_degradation(avant: float, apres: float, up: bool) -> bool:
    return _sens(avant, apres, up) == -1 and abs(apres - avant) >= VARIATION_FORTE * max(abs(avant), 1)


def tendance(serie: Sequence[Mapping]) -> dict | None:
    """Trend Indicator du dernier exercice. serie : du plus ancien au plus récent, chaque exercice étant
    {"exercice", "score", "plafonds": [...], "indicateurs": {clé: valeur}} ; seuls les 3 derniers comptent.
    None sans exercice précédent."""
    if len(serie) < 2:
        return None
    *_, n1, n = serie
    n2 = serie[-3] if len(serie) >= 3 else None

    signaux, ruptures = [], []
    for key, (label, up) in INDICATEURS.items():
        avant, apres = n1["indicateurs"].get(key), n["indicateurs"].get(key)
        sens = _sens(avant, apres, up)
        if sens:
            signaux.append({"key": key, "label": label, "sens": "hausse" if apres > avant else "baisse",
                            "qualite": "good" if sens > 0 else "bad", "avant": avant, "apres": apres})
        if key in SIGNE and avant is not None and apres is not None and avant >= 0 > apres:
            ruptures.append(f"{label} devenu négatif")
        elif avant is not None and apres is not None and _forte_degradation(avant, apres, up):
            # une forte baisse qui prolonge une baisse déjà constatée est une tendance, pas une rupture
            avant2 = n2["indicateurs"].get(key) if n2 else None
            if _sens(avant2, avant, up) != -1:
                ruptures.append(f"{label} : forte dégradation ({(apres - avant) / max(abs(avant), 1):+.0%})"
                                .replace("%", " %"))
    ruptures += [f"Nouveau garde-fou : {p}" for p in n["plafonds"] if p not in n1["plafonds"]]

    a, b = n1["score"], n["score"]
    delta = None if a is None or b is None else round(b - a, 1)
    connus = sum(n1["indicateurs"].get(k) is not None and n["indicateurs"].get(k) is not None for k in INDICATEURS)
    solde = ((sum(s["qualite"] == "good" for s in signaux) - sum(s["qualite"] == "bad" for s in signaux)) / connus
             if connus else 0.0)
    signal = solde if delta is None else (max(-1.0, min(1.0, delta / SCORE_FORT)) + solde) / 2
    niveau = next(code for minimum, code in NIVEAUX if signal >= minimum - 1e-9)
    return {"depuis": n1["exercice"], "delta": delta, "solde": round(solde, 2), "signal": round(signal, 2),
            "niveau": niveau, "signaux": signaux, "ruptures": ruptures}
