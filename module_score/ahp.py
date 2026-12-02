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
