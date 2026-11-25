"""EBE retraité : de l'EBE comptable (liasse) à un EBE représentatif de la performance récurrente.

Approche semi-automatique demandée par M. Akbi : l'utilisateur saisit chaque retraitement (montant, exercice,
source, justification) et le valide ; seuls les retraitements validés entrent dans l'EBE retraité. Les chiffres
historiques ne sont jamais modifiés : l'EBE retraité et ses multiples sont calculés à part.

Convention de signe : un montant positif augmente l'EBE (charge réintégrée, ex. loyer au-dessus du marché),
un montant négatif le diminue (charge manquante, ex. salaire du dirigeant à compter au prix du marché).
Fonctions pures, testées dans tests/test_retraitements.py.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

VERSION = "0.1.0"

# catégories proposées par M. Akbi (mail du 25/11/2026)
CATEGORIES: dict[str, str] = {
    "remuneration_dirigeant": "Rémunération et cotisations du dirigeant (coût de remplacement)",
    "famille": "Rémunérations des membres de la famille",
    "management_fees": "Management fees et prestations de sociétés liées",
    "depenses_personnelles": "Dépenses personnelles identifiées",
    "non_recurrent": "Charges ou produits d'exploitation non récurrents",
    "loyer": "Loyers immobiliers (murs détenus par le cédant)",
    "prestations_externes": "Prestations externes réorganisables",
    "charges_manquantes": "Charges récurrentes insuffisamment prises en compte",
    "autre": "Autre retraitement",
}
STATUTS = ("propose", "valide", "rejete")

# EBE normatif : moyenne pondérée des 3 derniers exercices (N, N-1, N-2), proposition de M. Akbi
PONDERATION_NORMATIF = (0.5, 0.3, 0.2)


def tableau_de_passage(ebe_comptable: float | None, retraitements: Iterable[Mapping]) -> dict:
    """De l'EBE comptable à l'EBE retraité : une ligne par retraitement validé, plus ceux en attente à part."""
    retraitements = list(retraitements)
    valides = [r for r in retraitements if r["statut"] == "valide"]
    total = sum(r["montant"] for r in valides)
    return {
        "ebe_comptable": ebe_comptable,
        "lignes": [{"id": r.get("id"), "categorie": r["categorie"], "libelle": r["libelle"], "montant": r["montant"]}
                   for r in valides],
        "total_retraitements": total,
        "ebe_retraite": None if ebe_comptable is None else ebe_comptable + total,
        "en_attente": sum(1 for r in retraitements if r["statut"] == "propose"),
        "en_attente_montant": sum(r["montant"] for r in retraitements if r["statut"] == "propose"),
    }


def ebe_normatif(serie: Sequence[tuple[int, float | None]], ponderation: Sequence[float] = PONDERATION_NORMATIF) -> dict | None:
    """EBE normatif de référence à partir de [(exercice, EBE retraité)], du plus ancien au plus récent.

    Moyenne pondérée des 3 derniers exercices disponibles (50/30/20), poids renormalisés s'il en manque.
    La moyenne simple est aussi donnée, ainsi qu'une alerte si le dernier exercice est nettement sous la moyenne :
    une moyenne favorable ne doit pas masquer une dégradation récente.
    """
    points = [(ex, v) for ex, v in serie if v is not None][-len(ponderation):]
    if not points:
        return None
    recents = list(reversed(points))   # N d'abord
    poids = ponderation[:len(recents)]
    pondere = sum(p * v for p, (_, v) in zip(poids, recents)) / sum(poids)
    simple = sum(v for _, v in recents) / len(recents)
    dernier = recents[0][1]
    alerte = None
    if len(recents) > 1 and dernier < pondere and abs(pondere - dernier) > 0.2 * abs(pondere):
        alerte = (f"Le dernier exercice ({recents[0][0]}) est nettement sous la moyenne pondérée : "
                  "vérifier s'il s'agit d'une dégradation durable avant de retenir cette moyenne.")
    return {
        "exercices": [ex for ex, _ in points],
        "ponderation": [round(p / sum(poids), 3) for p in poids],
        "moyenne_ponderee": pondere,
        "moyenne_simple": simple,
        "dernier": dernier,
        "alerte": alerte,
    }


def multiples(ebe_retraite: float | None, ca: float | None, prix: float | None, dette_nette: float | None) -> dict:
    """Ratios recalculés sur l'EBE retraité (à côté des ratios historiques, jamais à leur place)."""
    ok = ebe_retraite is not None and ebe_retraite > 0
    return {
        "taux_ebe_retraite": None if ebe_retraite is None or not ca else ebe_retraite / ca,
        "prix_sur_ebe_retraite": prix / ebe_retraite if ok and prix else None,
        "ve_sur_ebe_retraite": (prix + dette_nette) / ebe_retraite if ok and prix and dette_nette is not None else None,
    }
