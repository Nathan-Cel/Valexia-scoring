"""Génère le dictionnaire des données et le catalogue des ratios à partir du code (une seule source de vérité).

    python documentation/generer.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))

from module_ratios import AGGREGATES, DEFAULT_PARAMS, FIELDS, RATIOS  # noqa: E402
from app.backend.analysis import PARAM_LABELS  # noqa: E402
from module_ratios.glossaire import DEFINITIONS  # noqa: E402
from module_score import config  # noqa: E402

ENTETE = "<!-- Fichier généré par documentation/generer.py : ne pas modifier à la main. -->\n\n"


def _cellule(texte) -> str:
    return "" if texte is None else str(texte).replace("|", "\\|").replace("\n", " ")


def donnees() -> str:
    lignes = [ENTETE + "# Dictionnaire des données\n",
              "## Données lues dans la liasse\n", "| Clé | Libellé | Liasse (formulaire, code) | Définition |", "|---|---|---|---|"]
    lignes += [f"| `{k}` | {_cellule(f.label)} | {_cellule(f.liasse)} | {_cellule(DEFINITIONS.get(k))} |" for k, f in FIELDS.items()]
    lignes += ["", "Une clé suffixée `_N1` est la même donnée lue dans la liasse de l'exercice précédent.", "",
               "## Agrégats calculés\n", "| Clé | Libellé | Formule |", "|---|---|---|"]
    lignes += [f"| `{k}` | {_cellule(a.label)} | {_cellule(a.formula)} |" for k, a in AGGREGATES.items()]
    lignes += ["", "## Paramètres\n", "| Clé | Libellé | Valeur par défaut |", "|---|---|---|"]
    lignes += [f"| `{k}` | {_cellule(PARAM_LABELS.get(k, k))} | {_cellule(v)} |" for k, v in DEFAULT_PARAMS.items()]
    return "\n".join(lignes) + "\n"


def ratios() -> str:
    lignes = [ENTETE + "# Les 66 ratios\n",
              "Notation : note 0 à la borne x0, 100 à la borne x100, linéaire entre les deux ; « signe » : 100 si "
              "positif, sinon 0 ; « hors score » : calculé et affiché, mais pas noté. Détail dans `score.md`.\n",
              "| Id | Ratio | Formule | Unité | Sens | Priorité | Notation (x0 → x100) |", "|---|---|---|---|---|---|---|"]
    famille = None
    for r in RATIOS.values():
        if r.family != famille:
            famille = r.family
            lignes.append(f"| **{_cellule(famille)}** | | | | | | |")
        bornes = config.BORNES.get(r.id)
        notation = "hors score" if bornes is None else bornes if bornes == "signe" else f"{bornes[0]:g} → {bornes[1]:g}"
        lignes.append(f"| {r.id} | {_cellule(r.name)} | {_cellule(r.formula)} | {r.unit.value} | {r.sense} | "
                      f"{r.priority} | {notation} |")
    return "\n".join(lignes) + "\n"


if __name__ == "__main__":
    (ICI / "donnees.md").write_text(donnees(), encoding="utf-8")
    (ICI / "ratios.md").write_text(ratios(), encoding="utf-8")
    print("documentation/donnees.md et documentation/ratios.md régénérés.")
