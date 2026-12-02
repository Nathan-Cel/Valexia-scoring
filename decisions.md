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

## SCRUM-96 – Pondérations et AHP

- **Les poids de M. Akbi deviennent la version par défaut (0.2.0)**. L'ancienne (0.1.0) reste rejouable.
  → `module_score/config.py` (`VERSION`, `POIDS_FAMILLES`).
- **Seuls les poids des familles sont versionnés**, pas encore les bornes ni les plafonds (rien n'a changé dessus).
- **Les dossiers ne conservent pas la version qui les a produits** : l'interface recalcule toujours avec la version
  par défaut. L'outil de rejeu et de comparaison est en ligne de commande (`python -m module_score.comparer`).
- **Matrice AHP de départ** déduite des poids proposés (arrondis à l'échelle de Saaty) : elle sert de base de
  discussion, pas de résultat d'atelier. → `documentation/ponderations.md`.
- **La documentation va dans `documentation/`** : `docs/` contient les PDF des clients et n'est pas versionné.
