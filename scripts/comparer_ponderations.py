"""Compare les jeux de poids des familles (config.PONDERATIONS) sur les PDF d'un dossier (SCRUM-96).

    python scripts/comparer_ponderations.py              # PDF de testing_doc/
    python scripts/comparer_ponderations.py dossier/     # autre dossier de liasses

Affiche, pour chaque exercice et chaque jeu de poids, le score, la classe et la recommandation, puis les notes des
familles (elles ne dépendent pas des poids : seule leur moyenne change).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from module_extraction import extract_folder  # noqa: E402
from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent  # noqa: E402
from module_score import calculer_score, config  # noqa: E402


def main(dossier: str) -> None:
    bilans = extract_folder(dossier)
    noms = list(config.PONDERATIONS)
    print("| Exercice | " + " | ".join(noms) + " | Écart |")
    print("|---|" + "---:|" * len(noms) + "---:|")
    familles_par_exercice = {}
    for b in sorted(bilans, key=lambda b: b["exercice"]):
        resultats = calculer_tout(donnees_depuis_liasse(b, trouver_precedent(b, bilans)))
        scores = [calculer_score(resultats, p) for p in noms]
        cellules = [f"{s.score} ({s.classe}, {s.recommandation})" for s in scores]
        ecart = scores[-1].score - scores[0].score
        print(f"| {b['exercice']} | " + " | ".join(cellules) + f" | {ecart:+.1f} |")
        familles_par_exercice[b["exercice"]] = scores[0].familles
    print()
    exercices = sorted(familles_par_exercice)
    print("| Famille | " + " | ".join(f"poids {n}" for n in noms) + " | "
          + " | ".join(f"note {ex}" for ex in exercices) + " |")
    print("|---|" + "---:|" * (len(noms) + len(exercices)))
    for i, (num, nom) in enumerate(config.NOMS_FAMILLES.items()):
        poids = [str(config.PONDERATIONS[n][num]) for n in noms]
        notes = [str(familles_par_exercice[ex][i].note) for ex in exercices]
        print(f"| {nom} | " + " | ".join(poids) + " | " + " | ".join(notes) + " |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "testing_doc"))
