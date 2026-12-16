# Limites et dette technique

## Limites de l'analyse

- **Extraction** : seules les liasses 2050-2053 et 2033 sont lues. Pas d'OCR : un PDF scanné ou sans liasse
  (pages de l'expert-comptable seulement) n'est pas exploitable (SCRUM-59).
- **Paramètres provisoires** : bornes, poids, plafonds, seuils de tendance et d'alerte sont des propositions de
  l'équipe ou de M. Akbi, pas encore validés par un atelier AHP. Voir [../decisions.md](../decisions.md).
- **Grille généraliste** : les seuils ne dépendent ni du secteur ni de la taille (SCRUM-105).
- **Exercices non comparables** : un exercice de plus ou moins de 12 mois est signalé mais pas ramené à 12 mois ;
  une fusion ou une cession d'activité ne se voit pas dans la liasse.
- **Données de test** : 6 exercices réels lisibles (2 entreprises) ; le reste du Golden Dataset est synthétique.
- **Rapport IA** : le contrôle porte sur les nombres, pas sur le raisonnement ; testé avec de vrais appels (Groq le 2 décembre, modèle local le 9 décembre), qui ont montré des erreurs d'interprétation malgré des chiffres justes.
- **Valorisation et financement** : prix, WACC, flux prévisionnels et plan de financement sont saisis à la main ;
  le cash-flow disponible est estimé (EBE normatif − IS − dotations), sans plan d'affaires.

## Dette technique

- Les dossiers ne conservent pas la version du score qui les a produits : l'interface recalcule toujours avec
  la version courante (le rejeu existe en ligne de commande).
- Seuls les poids des familles sont versionnés ; les bornes et plafonds n'ont qu'une version.
- `benchmark/sensibilite.py` remplace temporairement des paramètres globaux de `module_score.config` : à ne pas
  lancer en parallèle d'un calcul.
- Notation au signe (100 ou 0) de la CAF, du FCF, du fonds de roulement et de la trésorerie : à remplacer par une
  notation rapportée au CA.
- Revue complète des ratios redondants à faire.
- Pas de critères d'acceptation dans les tickets Jira.
- Base SQLite locale, mono-utilisateur, sans authentification : outil de démonstration, pas un service en ligne.
