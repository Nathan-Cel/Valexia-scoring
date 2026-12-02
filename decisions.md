# Décisions à valider

Choix faits sans validation de l'équipe ni de M. Akbi, à revoir ensemble. Chaque décision indique où la modifier.

## SCRUM-95 – Score global sur 3 exercices

- **Pondération retenue : 50/30/20** (N, N-1, N-2), celle de M. Akbi. Le 60/30/10 est calculé et affiché au survol
  pour comparaison. → `module_score/config.py` (`PONDERATION_EXERCICES`, `PONDERATION_EXERCICES_VARIANTE`).
- **Exercice manquant** : chaque exercice garde le poids de son ancienneté, puis les poids sont renormalisés
  (N et N-2 seuls → 50/70 et 20/70). Un exercice manquant ne donne pas son poids au suivant.
- **Une bonne moyenne ne masque pas un risque récent** : si le dernier exercice perd au moins 3 points
  (`SEUIL_DEGRADATION`, même seuil que la tendance « modérée ») ou déclenche un garde-fou, le score global est
  plafonné au score du dernier exercice.
- **Pas de score global** si le dernier exercice n'a pas de score.
- **Affichage** : le score principal reste celui du dernier exercice ; le score global est une ligne de la carte
  VALEXIA Score. À décider : lequel des deux doit être « le » VALEXIA Score.
