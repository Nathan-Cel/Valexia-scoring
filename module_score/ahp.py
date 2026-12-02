"""AHP (méthode de Saaty) : poids des familles à partir de comparaisons deux à deux, et ratio de cohérence.

matrice[i][j] = importance de la famille i par rapport à j, sur l'échelle 1 à 9 (1 = égale, 3 = modérée,
5 = forte, 7 = très forte, 9 = extrême ; 1/3 si j est modérément plus importante que i, etc.).
Un ratio de cohérence (CR) inférieur à 0,10 est jugé acceptable.
"""
from __future__ import annotations

from collections.abc import Sequence

# indice aléatoire de Saaty selon la taille de la matrice
INDICE_ALEATOIRE = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}
CR_MAX = 0.10


def ahp(matrice: Sequence[Sequence[float]], iterations: int = 100) -> tuple[list[float], float]:
    """(poids normalisés, ratio de cohérence) : vecteur propre principal, calculé par la méthode des puissances."""
    n = len(matrice)
    poids = [1 / n] * n
    for _ in range(iterations):
        produit = [sum(matrice[i][j] * poids[j] for j in range(n)) for i in range(n)]
        poids = [x / sum(produit) for x in produit]
    produit = [sum(matrice[i][j] * poids[j] for j in range(n)) for i in range(n)]
    lambda_max = sum(produit[i] / poids[i] for i in range(n)) / n
    if n < 3:
        return poids, 0.0
    return poids, ((lambda_max - n) / (n - 1)) / INDICE_ALEATOIRE[n]


def lire_csv(chemin: str) -> tuple[list[int], list[list[float]]]:
    """(familles, matrice) d'un CSV d'atelier : en-tête « famille,5,3,8,… », puis une ligne par famille.

    Les cellules acceptent « 3 », « 1/3 » ou « 0,333 ». Seul le triangle supérieur est lu : le triangle inférieur
    est déduit (a_ji = 1 / a_ij) et la diagonale vaut 1. Modèle : documentation/atelier_ahp.csv.
    """
    import csv
    from fractions import Fraction

    with open(chemin, newline="", encoding="utf-8") as f:
        lignes = [ligne for ligne in csv.reader(f) if any(c.strip() for c in ligne)]
    familles = [int(c) for c in lignes[0][1:]]
    n = len(familles)
    if len(lignes) - 1 != n or [int(ligne[0]) for ligne in lignes[1:]] != familles:
        raise ValueError("les familles doivent être les mêmes, dans le même ordre, en ligne et en colonne")
    matrice = [[1.0] * n for _ in range(n)]
    for i, ligne in enumerate(lignes[1:]):
        for j in range(i + 1, n):
            matrice[i][j] = float(Fraction(ligne[1 + j].strip().replace(",", ".")))
            if matrice[i][j] <= 0:
                raise ValueError(f"valeur non positive : famille {familles[i]} / famille {familles[j]}")
            matrice[j][i] = 1 / matrice[i][j]
    return familles, matrice


def main(argv: Sequence[str] | None = None) -> int:
    """python -m module_score.ahp documentation/atelier_ahp.csv : poids (sur 100) et CR de la matrice d'atelier."""
    import sys

    from .config import NOMS_FAMILLES

    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("usage : python -m module_score.ahp <matrice.csv>")
        return 2
    familles, matrice = lire_csv(argv[0])
    poids, cr = ahp(matrice)
    for f, p in sorted(zip(familles, poids), key=lambda x: -x[1]):
        print(f"{NOMS_FAMILLES.get(f, f):<28} {100 * p:5.1f}")
    print(f"CR = {cr:.4f} : {'cohérent' if cr < CR_MAX else 'à revoir'} (seuil {CR_MAX})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
