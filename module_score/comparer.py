"""Rejoue des liasses avec deux versions des paramètres du score et montre ce qui change.

    python -m module_score.comparer testing_doc                 # 0.1.0 contre la version actuelle
    python -m module_score.comparer dossier/ fichier.pdf --a 0.1.0 --b 0.2.0
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping
from pathlib import Path

from module_ratios import RatioResult

from . import config
from .score import calculer_score


def comparer(resultats: Mapping[str, RatioResult], version_a: str, version_b: str) -> dict:
    """Score et classe avec les deux versions, et l'écart de score."""
    a, b = calculer_score(resultats, version_a), calculer_score(resultats, version_b)
    return {
        "a": (a.score, a.classe),
        "b": (b.score, b.classe),
        "ecart": None if a.score is None or b.score is None else round(b.score - a.score, 1),
    }


def _bilans(chemins: list[str]) -> list[dict]:
    from module_extraction import extract_bilan
    pdfs = [p for c in map(Path, chemins) for p in (sorted(c.rglob("*.pdf")) if c.is_dir() else [c])]
    bilans = []
    for pdf in pdfs:
        bilan = extract_bilan(str(pdf))
        if bilan.get("date_cloture"):   # PDF sans liasse lisible (scanné, autre document) : ignoré
            bilan["fichier"] = pdf.name
            bilans.append(bilan)
    return bilans


def main() -> None:
    from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("chemins", nargs="+", help="PDF de liasses ou dossiers")
    parser.add_argument("--a", default="0.1.0", choices=config.POIDS_FAMILLES)
    parser.add_argument("--b", default=config.VERSION, choices=config.POIDS_FAMILLES)
    args = parser.parse_args()

    bilans = _bilans(args.chemins)
    # une liasse présente deux fois (bilan et liasse du même exercice) n'est comptée qu'une fois
    uniques = {(b["siret"], b["date_cloture"]): b for b in bilans}
    print(f"{'Entreprise':<20} {'Exercice':>8} {args.a:>12} {args.b:>12} {'Écart':>7}")
    for b in sorted(uniques.values(), key=lambda b: (b["entreprise"] or "", b["date_cloture"])):
        c = comparer(calculer_tout(donnees_depuis_liasse(b, trouver_precedent(b, bilans))), args.a, args.b)
        fmt = lambda s: "—" if s[0] is None else f"{s[0]:.1f} ({s[1]})"
        ecart = "—" if c["ecart"] is None else f"{c['ecart']:+.1f}"
        print(f"{(b['entreprise'] or '?')[:20]:<20} {b['exercice']:>8} {fmt(c['a']):>12} {fmt(c['b']):>12} {ecart:>7}")


if __name__ == "__main__":
    main()
