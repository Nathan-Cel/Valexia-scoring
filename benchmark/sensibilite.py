"""Analyse de sensibilité du VALEXIA score (SCRUM-101) : de combien le score bouge quand on change un paramètre ?

  - poids de chaque famille : ± DELTA_POIDS points ;
  - bornes de notation des ratios : intervalle élargi ou resserré de ± ECART_BORNES autour de son milieu ;
  - limites des classes A-E : ± DELTA_CLASSE points.

    python -m benchmark.sensibilite                  # Golden Dataset synthétique
    python -m benchmark.sensibilite docs/            # + liasses réelles (PDF ou dossiers)
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager

from module_ratios import RatioResult, calculer_tout
from module_score import calculer_score, config

from .golden import PROFILS

DELTA_POIDS = 5
ECART_BORNES = 0.10
DELTA_CLASSE = 2


@contextmanager
def _parametres(poids: dict | None = None, bornes: dict | None = None):
    """Remplace temporairement les poids de la version courante et/ou les bornes."""
    anciens_poids, anciennes_bornes = config.POIDS_FAMILLES[config.VERSION], config.BORNES
    config.POIDS_FAMILLES[config.VERSION] = poids or anciens_poids
    config.BORNES = bornes or anciennes_bornes
    try:
        yield
    finally:
        config.POIDS_FAMILLES[config.VERSION], config.BORNES = anciens_poids, anciennes_bornes


def _bornes(facteur: float) -> dict:
    sortie = {}
    for rid, b in config.BORNES.items():
        if b == "signe":
            sortie[rid] = b
        else:
            milieu, demi = (b[0] + b[1]) / 2, (b[1] - b[0]) / 2 * facteur
            sortie[rid] = (milieu - demi, milieu + demi)
    return sortie


def _classe(score: float, decalage: float) -> str:
    return next(c for minimum, c, _ in config.CLASSES if score >= minimum + decalage or minimum == 0)


def analyser(dossiers: dict[str, dict[str, RatioResult]]) -> list[dict]:
    """Pour chaque variation : écart de score moyen et maximal, nombre de dossiers qui changent de classe."""
    base = {nom: calculer_score(r) for nom, r in dossiers.items()}
    base = {nom: s for nom, s in base.items() if s.score is not None}

    def mesure(libelle: str, scores: dict[str, float], classes: dict[str, str]) -> dict:
        ecarts = [abs(scores[n] - base[n].score) for n in base]
        return {"variation": libelle, "ecart_moyen": round(sum(ecarts) / len(ecarts), 2),
                "ecart_max": round(max(ecarts), 1), "changements_de_classe": sum(classes[n] != base[n].classe for n in base)}

    def rejouer(**params) -> tuple[dict, dict]:
        with _parametres(**params):
            s = {n: calculer_score(dossiers[n]) for n in base}
        return {n: x.score for n, x in s.items()}, {n: x.classe for n, x in s.items()}

    lignes = []
    for num, delta in ((n, d) for n in config.NOMS_FAMILLES for d in (-DELTA_POIDS, DELTA_POIDS)):
        poids = dict(config.POIDS_FAMILLES[config.VERSION])
        poids[num] = max(0, poids[num] + delta)
        lignes.append(mesure(f"Poids {config.NOMS_FAMILLES[num]} {delta:+d}", *rejouer(poids=poids)))
    for facteur in (1 - ECART_BORNES, 1 + ECART_BORNES):
        lignes.append(mesure(f"Bornes des ratios ×{facteur:.1f}", *rejouer(bornes=_bornes(facteur))))
    for d in (-DELTA_CLASSE, DELTA_CLASSE):
        scores = {n: s.score for n, s in base.items()}
        lignes.append(mesure(f"Limites des classes {d:+d} pts", scores, {n: _classe(s.score, d) for n, s in base.items()}))
    return lignes


def main() -> None:
    from module_ratios import donnees_depuis_liasse, trouver_precedent
    from module_score.comparer import _bilans

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("chemins", nargs="*", help="PDF de liasses ou dossiers à ajouter au Golden Dataset")
    args = parser.parse_args()

    dossiers = {f"{nom} {i + 1}": calculer_tout(ex) for nom, serie in PROFILS.items() for i, ex in enumerate(serie)}
    bilans = _bilans(args.chemins) if args.chemins else []
    for b in {(b["siret"], b["date_cloture"]): b for b in bilans}.values():
        dossiers[f"{b['entreprise']} {b['exercice']}"] = calculer_tout(donnees_depuis_liasse(b, trouver_precedent(b, bilans)))

    print(f"{len(dossiers)} exercices\n{'Variation':<42} {'Écart moyen':>11} {'Écart max':>9} {'Chgt classe':>11}")
    for ligne in analyser(dossiers):
        print(f"{ligne['variation']:<42} {ligne['ecart_moyen']:>11.2f} {ligne['ecart_max']:>9.1f} {ligne['changements_de_classe']:>11}")


if __name__ == "__main__":
    main()
