# Trend Indicator et Risk Engine

## Trend Indicator (SCRUM-98)

Code : `module_score/tendance.py`. Exercices pris en compte : ceux des 3 dernières années ; la tendance compare le
dernier exercice au précédent disponible, et l'avant-dernier sert à repérer les ruptures.

**Indicateurs** : chiffre d'affaires, EBE comptable, EBE retraité (s'il y a des retraitements validés), CAF, free
cash flow, trésorerie nette, dette nette et BFR d'exploitation (ces deux derniers : plus bas = mieux). Une variation
de moins de 2 % est jugée stable.

**Niveau** : moyenne de deux signaux compris entre −1 et +1 :
- évolution du VALEXIA score (±10 points = ±1, au-delà plafonné) ;
- solde des indicateurs = (nombre en amélioration − nombre en dégradation) / nombre d'indicateurs connus.

| Signal combiné | Niveau |
|---|---|
| ≥ 0,5 | Amélioration significative |
| ≥ 0,15 | Amélioration modérée |
| > −0,15 | Stabilité |
| > −0,5 | Dégradation modérée |
| ≤ −0,5 | Dégradation significative |

**Ruptures récentes** (affichées à part, quel que soit le niveau) :
- EBE, EBE retraité, CAF, FCF ou trésorerie nette qui passe de positif à négatif ;
- dégradation d'au moins 20 % d'un indicateur qui ne se dégradait pas l'année précédente ;
- garde-fou déclenché sur le dernier exercice et pas sur le précédent.

Exemple réel : ENTREPRISE-A 2025 (score −12,6 points, solde +0,29 grâce au BFR et à la dette) : « Dégradation modérée »,
avec les ruptures « EBE devenu négatif », « CAF devenue négative » et le garde-fou « EBE négatif ».

## Risk Engine (SCRUM-99)

Code : `module_risques/__init__.py`. Chaque alerte a un niveau, une explication chiffrée, les données qui l'ont
déclenchée (clé, exercice, valeur) et une vérification à mener. Les alertes s'affichent dans les Risques de
l'Executive Summary, et leurs vérifications en tête des Prochaines vérifications.

**Sur le dernier exercice**, quel que soit l'historique :

| Niveau | Alerte | Règle |
|---|---|---|
| Critical | Capitaux propres négatifs | R05.1 < 0 |
| Critical | Capitaux propres < moitié du capital social | R05.9 < 0,5 (obligation légale) |
| Critical | Trésorerie nette négative et liquidité < 1 | R10.3 < 0 et R06.2 < 1 |
| Major | EBE négatif | EBE < 0 |
| Major | Dette nette > 6 années d'EBE | R05.4 > 6 |
| Major | CAF négative | CAF < 0 |
| Warning | Résultat net négatif | RN < 0 |
| Warning | Délai clients élevé | R07.3 > 90 jours |

**Sur les 3 derniers exercices** :

| Niveau | Alerte | Règle |
|---|---|---|
| Critical | EBE négatif récurrent | EBE < 0 sur le dernier exercice et au moins un autre (remplace « EBE négatif ») |
| Major | CA en baisse continue | baisse sur chacun des 3 exercices |
| Warning | Endettement net en hausse continue | hausse sur chacun des 3 exercices |
| Warning | Dégradation du BFR | + 15 jours de CA ou plus en un an (R07.2) |
| Warning | Créances clients en forte hausse | + 20 jours ou plus de délai clients en un an (R07.3) |

Les 5 garde-fous qui plafonnent le score (`module_score/config.py`) restent inchangés ; ils se retrouvent tous
parmi ces alertes.
