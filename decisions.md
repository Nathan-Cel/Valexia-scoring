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

## SCRUM-98 – Trend Indicator

- **Niveau = moyenne à parts égales** de l'évolution du score (±10 pts = ±1) et du solde des indicateurs ; seuils
  0,5 / 0,15 / −0,15 / −0,5. → `module_score/tendance.py` (`SCORE_FORT`, `NIVEAUX`).
- **Ruptures** : passage en négatif, dégradation ≥ 20 % après une année sans dégradation, nouveau garde-fou.
  Elles sont listées mais **ne modifient pas le niveau** : ENTREPRISE-A 2025 reste « modérée » malgré un EBE devenu
  négatif, parce que BFR, dette et trésorerie s'améliorent. À discuter.
- **Trésorerie nette gardée** parmi les indicateurs (elle n'est pas dans le ticket mais était dans la règle
  provisoire). **Baisse du BFR = amélioration**, en valeur absolue (pas rapportée au CA).
- **Exercice N-1 manquant** : la tendance compare au précédent disponible dans les 3 dernières années.

## SCRUM-99 – Risk Engine

- **Classement des alertes** (voir `documentation/tendance-et-risques.md`) : les 3 situations qui menacent la
  continuité (capitaux propres négatifs ou sous la moitié du capital, crise de trésorerie) et l'EBE négatif
  récurrent sont Critical ; EBE négatif, dette > 6 ans d'EBE, CAF négative et CA en baisse continue sont Major.
- **Seuils** : délai clients 90 jours, hausse du BFR 15 jours de CA, hausse du délai clients 20 jours.
  → constantes en tête de `module_risques/__init__.py`.
- **EBE négatif récurrent** exige que le dernier exercice soit négatif : un EBE redevenu positif ne déclenche rien.
- **Les garde-fous du score ne changent pas** : le Risk Engine ne modifie pas le score, il s'affiche à côté.
- **Nouveau module `module_risques`** à la racine, comme les autres briques.

## SCRUM-100 – Brique IA

- **Fournisseur au choix** (02/12) : API « chat completions » compatible OpenAI, configurée par
  `VALEXIA_LLM_MODEL` (`fournisseur/modèle`) et `VALEXIA_LLM_API_KEY`. Fournisseurs connus : OpenAI, Anthropic,
  Mistral, Gemini, Groq, OpenRouter, DeepSeek, Ollama ; autre service compatible via `VALEXIA_LLM_BASE_URL`.
  → `module_rapport/__init__.py` (`FOURNISSEURS`, `config_llm`). Coût : un appel par clic (gratuit en local).
- **Sortie JSON demandée dans la consigne** (avec le schéma) puis validée par Pydantic, une nouvelle tentative si
  la réponse est invalide : le mode « sortie structurée » n'existe pas chez tous les fournisseurs.
- **Plus de repli automatique** en cas de refus (propre à l'API Anthropic) : le refus est affiché.
- **Les faits sont pré-formatés** (« 1 347 936 € ») : le modèle recopie, ne calcule pas. Tout nombre absent des
  faits est signalé dans le rapport, pas supprimé. Les entiers ≤ 10 sont admis sans contrôle.
- **Rapport en Markdown** téléchargé, pas de PDF ni d'affichage dans l'interface.
- **Génération à la demande** (bouton), jamais automatique, et rien n'est enregistré en base.
- **Jamais testé avec un vrai appel** : aucune clé API disponible. À essayer avant la démo.

## SCRUM-101 – Golden Dataset et sensibilité

- **Golden Dataset synthétique** faute de liasses réelles : 7 profils fictifs, comportements attendus fixés par
  l'équipe (pas par un expert). À compléter par 8 entreprises réelles pour le Benchmark 10.
- **Les PDF de `docs/` ne sont pas versionnés** (données des clients) : les tests ne les utilisent pas, les
  résultats réels sont dans `documentation/benchmark.md`.
- **Variations testées** : poids ± 5 points, bornes ± 10 %, limites de classes ± 2 points. Les plafonds et les
  seuils du Risk Engine ne sont pas encore inclus.

## SCRUM-106 – Valorisation approfondie et faisabilité du financement

- **Seuils bancaires usuels, non validés** : apport ≥ 30 % des besoins, dette d'acquisition ≤ 4 années d'EBE
  normatif, DSCR ≥ 1,25 (confortable), < 1 (non remboursable). → constantes de `module_valorisation/__init__.py`.
- **Cash-flow disponible = EBE normatif − IS théorique (25 %) − investissements de maintien**, estimés égaux aux
  dotations aux amortissements du dernier exercice. Pas de remontée de dividendes holding modélisée.
- **Dette remboursée par annuités constantes** (7 ans par défaut), **crédit vendeur sans intérêts** remboursé par
  parts égales (1 an par défaut).
- **Calcul sur le dernier exercice** uniquement ; le plan de financement n'est calculé que si l'apport ou la dette
  est saisi. La valorisation n'entre toujours pas dans le score.
- **Multiples sur 3 bases** (EBE comptable, retraité, normatif) ; pas de multiple sur un EBE négatif.
- **Affichage dans l'onglet Hypothèses**, sous le formulaire.
