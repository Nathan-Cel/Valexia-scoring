"""Atelier de pondération AHP (méthode de Saaty) pour les poids des familles du VALEXIA score (SCRUM-96).

Principe :
  1. on compare les familles deux à deux sur l'échelle de Saaty (1 = aussi importante, 3 = un peu plus,
     5 = nettement plus, 7 = beaucoup plus, 9 = extrêmement plus ; 2, 4, 6, 8 = intermédiaires ;
     1/3, 1/5... quand c'est l'autre famille qui l'emporte) ;
  2. les poids sont le vecteur propre principal de la matrice, ramené à 100 ;
  3. le ratio de cohérence (CR) dit si les comparaisons se contredisent : CR < 0,10 est acceptable,
     au-delà il faut revoir les comparaisons les plus éloignées de la matrice cohérente.

Pur Python, sans dépendance. Ligne de commande :

    python -m module_score.ahp                  # matrice proposée à partir des poids de M. Akbi
    python -m module_score.ahp matrice.csv      # matrice remplie pendant l'atelier

Le CSV a une ligne d'en-tête avec les numéros de famille (dans le même ordre en ligne et en colonne), puis une
ligne par famille commençant par son numéro ; les cellules acceptent « 3 », « 1/3 » ou « 0.333 ». Seul le
triangle supérieur est lu : le triangle inférieur est déduit (a_ji = 1 / a_ij), la diagonale vaut 1.
"""
from __future__ import annotations

import csv
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from . import config

# Indice aléatoire de Saaty (cohérence moyenne d'une matrice tirée au hasard), selon la taille n.
INDICE_ALEATOIRE = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}
SEUIL_COHERENCE = 0.10
ECHELLE_SAATY = (1, 2, 3, 4, 5, 6, 7, 8, 9)

Matrice = list[list[float]]


@dataclass
class ResultatAHP:
    familles: list[int]            # ordre des lignes / colonnes
    poids: dict[int, float]        # sur 100
    lambda_max: float
    indice_coherence: float        # CI = (λmax − n) / (n − 1)
    ratio_coherence: float         # CR = CI / RI
    coherent: bool                 # CR < SEUIL_COHERENCE

    def poids_arrondis(self) -> dict[int, int]:
        """Poids entiers qui font exactement 100 (méthode du plus fort reste), pour config.PONDERATIONS."""
        bas = {f: math.floor(p) for f, p in self.poids.items()}
        reste = 100 - sum(bas.values())
        for f in sorted(self.poids, key=lambda f: self.poids[f] - bas[f], reverse=True)[:reste]:
            bas[f] += 1
        return bas


def verifier_matrice(a: Matrice, tolerance: float = 1e-6) -> None:
    """Lève ValueError si la matrice n'est pas carrée, positive, de diagonale 1 et réciproque."""
    n = len(a)
    if n == 0 or any(len(ligne) != n for ligne in a):
        raise ValueError("la matrice doit être carrée et non vide")
    for i in range(n):
        if abs(a[i][i] - 1) > tolerance:
            raise ValueError(f"diagonale différente de 1 en ({i}, {i})")
        for j in range(n):
            if a[i][j] <= 0:
                raise ValueError(f"valeur non positive en ({i}, {j})")
            if abs(a[i][j] * a[j][i] - 1) > 1e-3:
                raise ValueError(f"matrice non réciproque en ({i}, {j}) : {a[i][j]} × {a[j][i]} ≠ 1")


def vecteur_propre(a: Matrice, iterations: int = 1000, tolerance: float = 1e-12) -> tuple[list[float], float]:
    """(vecteur propre principal normalisé à 1, λmax), par la méthode de la puissance itérée."""
    n = len(a)
    w = [1.0 / n] * n
    for _ in range(iterations):
        aw = [sum(a[i][j] * w[j] for j in range(n)) for i in range(n)]
        total = sum(aw)
        suivant = [x / total for x in aw]
        if max(abs(x - y) for x, y in zip(suivant, w)) < tolerance:
            w = suivant
            break
        w = suivant
    aw = [sum(a[i][j] * w[j] for j in range(n)) for i in range(n)]
    lambda_max = sum(aw[i] / w[i] for i in range(n)) / n
    return w, lambda_max


def analyser(a: Matrice, familles: Sequence[int] | None = None) -> ResultatAHP:
    """Poids (sur 100) et cohérence d'une matrice de comparaisons par paires."""
    verifier_matrice(a)
    n = len(a)
    familles = list(familles) if familles is not None else list(range(1, n + 1))
    if len(familles) != n:
        raise ValueError("autant de familles que de lignes dans la matrice")
    w, lambda_max = vecteur_propre(a)
    ci = (lambda_max - n) / (n - 1) if n > 2 else 0.0
    ri = INDICE_ALEATOIRE.get(n)
    if ri is None:
        raise ValueError(f"indice aléatoire inconnu pour n = {n}")
    cr = ci / ri if ri else 0.0
    return ResultatAHP(familles, {f: 100 * x for f, x in zip(familles, w)}, lambda_max, ci, cr,
                       cr < SEUIL_COHERENCE)


def arrondir_saaty(x: float) -> float:
    """Valeur la plus proche sur l'échelle de Saaty (1..9 et 1/2..1/9), en échelle logarithmique."""
    if x <= 0:
        raise ValueError("valeur non positive")
    inverse = x < 1
    y = 1 / x if inverse else x
    proche = min(ECHELLE_SAATY, key=lambda v: abs(math.log(y) - math.log(v)))
    return 1 / proche if inverse else float(proche)


def matrice_depuis_poids(poids: Mapping[int, float], saaty: bool = True) -> tuple[list[int], Matrice]:
    """Matrice de comparaisons déduite d'un jeu de poids : a_ij = w_i / w_j, arrondie à l'échelle de Saaty.

    Sans arrondi, la matrice est parfaitement cohérente (CR = 0) et redonne les poids. Avec l'arrondi, c'est
    une matrice de départ réaliste pour l'atelier : chaque case est un jugement que M. Akbi confirme ou corrige.
    """
    familles = list(poids)
    a = [[poids[i] / poids[j] for j in familles] for i in familles]
    if saaty:
        n = len(familles)
        for i in range(n):
            for j in range(i + 1, n):
                a[i][j] = arrondir_saaty(a[i][j])
                a[j][i] = 1 / a[i][j]
    return familles, a


def _lire_valeur(texte: str) -> float:
    return float(Fraction(texte.strip().replace(",", ".")))


def lire_csv(chemin: str) -> tuple[list[int], Matrice]:
    """Matrice d'un CSV d'atelier (voir la docstring du module) ; seul le triangle supérieur est lu."""
    with open(chemin, newline="", encoding="utf-8") as f:
        lignes = [l for l in csv.reader(f) if any(c.strip() for c in l)]
    familles = [int(c) for c in lignes[0][1:]]
    n = len(familles)
    if len(lignes) - 1 != n:
        raise ValueError("autant de lignes que de colonnes")
    a = [[1.0] * n for _ in range(n)]
    for i, ligne in enumerate(lignes[1:]):
        if int(ligne[0]) != familles[i]:
            raise ValueError("les familles doivent être dans le même ordre en ligne et en colonne")
        for j in range(i + 1, n):
            a[i][j] = _lire_valeur(ligne[1 + j])
            a[j][i] = 1 / a[i][j]
    return familles, a


def formater(familles: Sequence[int], a: Matrice, r: ResultatAHP) -> str:
    """Matrice, poids et cohérence en Markdown (pour docs/ponderations_ahp.md)."""
    def cellule(x: float) -> str:
        if abs(x - round(x)) < 1e-9:
            return str(int(round(x)))
        return f"1/{int(round(1 / x))}" if abs(1 / x - round(1 / x)) < 1e-9 else f"{x:.2f}"

    noms = {f: config.NOMS_FAMILLES.get(f, str(f)) for f in familles}
    entete = "| | " + " | ".join(noms[f] for f in familles) + " |"
    lignes = [entete, "|" + "---|" * (len(familles) + 1)]
    for i, f in enumerate(familles):
        lignes.append(f"| **{noms[f]}** | " + " | ".join(cellule(x) for x in a[i]) + " |")
    lignes += ["", "| Famille | Poids AHP | Poids arrondi |", "|---|---:|---:|"]
    arrondis = r.poids_arrondis()
    for f in sorted(familles, key=lambda f: -r.poids[f]):
        lignes.append(f"| {noms[f]} | {r.poids[f]:.1f} | {arrondis[f]} |")
    lignes += ["", f"λmax = {r.lambda_max:.3f} ; CI = {r.indice_coherence:.4f} ; "
                   f"CR = {r.ratio_coherence:.4f} ({'cohérent' if r.coherent else 'à revoir'}, seuil {SEUIL_COHERENCE})"]
    return "\n".join(lignes)


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv:
        familles, a = lire_csv(argv[0])
    else:
        familles, a = matrice_depuis_poids(config.PONDERATIONS["akbi-2026-11-25"])
    print(formater(familles, a, analyser(a, familles)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
