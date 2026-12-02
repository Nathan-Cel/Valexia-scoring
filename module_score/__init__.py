"""module_score – VALEXIA score : note de 0 à 100, classe A-E et recommandation, à partir des 66 ratios.

Utilisation dans la pipeline, juste après le calcul des ratios :

    from module_ratios import calculer_tout, donnees_depuis_liasse, trouver_precedent
    from module_score import calculer_score

    resultats = calculer_tout(donnees_depuis_liasse(bilan, precedent), params={"PRIX": 900_000})
    s = calculer_score(resultats)
    s.score, s.classe, s.appreciation      # ex. 63.2, "C", "Moyen"
    s.recommandation, s.confiance          # ex. "À approfondir", 0.92
    s.familles                             # note de chaque famille (pour l'interface)
    s.ratios                               # note de chaque ratio

Méthode :
  1. chaque ratio devient une note 0-100 entre deux bornes (config.BORNES) ;
  2. note de famille = moyenne des notes pondérée par la priorité (P1 = 3, P2 = 2, P3 = 1) ;
  3. score = moyenne des familles pondérée par config.FAMILLES (valorisation exclue : elle donne la note de prix) ;
     autre jeu de poids : calculer_score(resultats, "equipe-0.1.0") ; poids par AHP : module_score.ahp ;
  4. des règles éliminatoires plafonnent le score (config.PLAFONDS) ;
  5. un ratio manquant n'est jamais noté 0 : il est retiré et l'indice de confiance baisse.

Tous les paramètres sont PROVISOIRES (config.VERSION) en attendant la validation de M. Akbi.
"""
from . import config
from .score import NoteFamille, NoteRatio, ScoreResult, calculer_score, noter_ratio

__all__ = ["config", "NoteFamille", "NoteRatio", "ScoreResult", "calculer_score", "noter_ratio"]
