# Méthode du VALEXIA score

Paramètres : `module_score/config.py` (version courante dans `VERSION`). Tous sont provisoires, en attente de
validation par M. Akbi.

## Score annuel (`module_score/score.py`)

1. **Note de chaque ratio** sur 0-100, linéaire entre deux bornes (`BORNES`, listées dans [ratios.md](ratios.md)).
   Un ratio en euros dépendant de la taille est noté au signe (100 si positif, 0 sinon).
2. **Ratio manquant** (donnée absente) : jamais noté 0, il est retiré et la complétude baisse.
   **Ratio non significatif** (dénominateur nul ou négatif) : note imposée si la cause est connue
   (`NOTE_SI_NON_SIGNIFICATIF`, ex. 0 si l'EBE est négatif), sinon retiré.
3. **Note de famille** : moyenne des notes pondérée par la priorité (P1 = 3, P2 = 2, P3 = 1). Une famille sans
   aucun ratio P1 calculé n'est pas notée.
4. **Score** : moyenne des 9 familles notées, pondérée par `POIDS_FAMILLES` (voir [ponderations.md](ponderations.md)).
   La valorisation n'entre pas dans le score : elle donne une **note de prix** à part (Prix/EBE, VE/EBE, PER, VAN).
5. **Garde-fous** : le score est plafonné si une situation grave est détectée (plafond le plus bas retenu).

   | Situation | Plafond |
   |---|---:|
   | Capitaux propres négatifs | 20 |
   | Capitaux propres < moitié du capital social | 30 |
   | EBE négatif | 40 |
   | Trésorerie nette négative et liquidité générale < 1 | 40 |
   | Dette nette > 6 années d'EBE | 50 |

6. **Classe** lue sur le score arrondi : A ≥ 80 (Excellent), B ≥ 65 (Bon), C ≥ 50 (Moyen), D ≥ 35 (Fragile),
   E (Critique).
7. **Recommandation** : Défavorable en D ou E ; sinon Favorable (A, B) ou À approfondir (C), « À négocier » si la
   note de prix est sous 50. Suspendue si le bilan est incohérent ou si le CA, le résultat ou les capitaux propres
   manquent.

## Score global sur 3 exercices (`module_score/pluriannuel.py`)

Moyenne des scores annuels pondérée 50/30/20 (N, N-1, N-2) ; le 60/30/10 est donné pour comparaison. Un exercice
manquant est retiré et les poids des autres renormalisés selon leur ancienneté. Si le dernier exercice perd au
moins 3 points ou déclenche un garde-fou, le score global ne dépasse pas le sien.

## Confidence Score (`module_score/confiance.py`)

| Dimension | Poids | Mesure |
|---|---:|---|
| Complétude | 35 % | Part du poids des ratios réellement calculés |
| Fiabilité de l'extraction | 25 % | Part des données lues dans le PDF (ni absentes, ni saisies à la main) |
| Cohérence comptable | 25 % | Part des contrôles comptables réussis (`module_controles`) |
| Actualité | 15 % | Exercices disponibles sur 3, durée de 12 mois, comptes clos depuis moins de 18 mois |

Niveaux : élevée ≥ 90 %, satisfaisante ≥ 75 %, indicative ≥ 60 %, insuffisante en dessous. Sous 60 %, le score
est affiché comme indicatif.

## EBE retraité (`module_ratios/retraitements.py`)

L'utilisateur saisit chaque retraitement (catégorie, montant, source, justification) et le valide ; seuls les
retraitements validés comptent. Les montants de la liasse ne sont jamais modifiés.

- **Tableau de passage** : EBE comptable + retraitements validés = EBE retraité (montant positif = charge
  réintégrée, négatif = charge manquante).
- **EBE normatif** : moyenne 50/30/20 des EBE retraités des 3 derniers exercices, avec alerte si le dernier est
  nettement sous la moyenne.
- **Multiples recalculés** sur l'EBE retraité : taux d'EBE, Prix / EBE, VE / EBE, à côté des ratios historiques.

## Versionnement

Chaque ratio porte sa version de formule (`version`), chaque score la version des paramètres qui l'a produit.
Un dossier peut être rejoué avec une ancienne version et comparé : `python -m module_score.comparer`.
