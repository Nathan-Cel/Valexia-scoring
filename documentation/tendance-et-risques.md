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
