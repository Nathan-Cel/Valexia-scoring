# Brique IA et rapport utilisateur (SCRUM-100)

Principe VALEXIA : le moteur calcule, l'IA interprète, les sources justifient, l'humain décide.

## Fonctionnement

1. `faits_depuis_vue` rassemble les **faits vérifiés** du dossier, déjà mis en forme : scores par exercice et score
   global, recommandation, Confidence Score, tendance et ruptures, alertes du Risk Engine, chiffres clés sur 3 ans,
   EBE retraité, notes des familles, ratios forts et faibles, vérifications prévues.
2. `generer` les envoie à Claude (`claude-opus-5-5`, effort `high`) avec des consignes strictes : n'utiliser que ces
   chiffres, les recopier tels quels, ne rien calculer, dire quand une information manque. La réponse est un
   objet structuré validé (Pydantic) : synthèse, interprétation, points de vigilance, questions au cédant,
   documents à demander, prochaines actions. En cas de refus du modèle, l'API relance sur un modèle de repli.
3. `verifier` extrait tous les nombres du texte et signale ceux qui ne figurent pas dans les faits ; ils sont
   affichés en tête du rapport.
4. `markdown` produit le **rapport utilisateur** (fichier `.md`), distinct du **rapport technique** (interface,
   export CSV des 66 ratios).

## Utilisation

Bouton « Rapport IA » du tableau de bord (API `POST /api/companies/{id}/rapport`). Nécessite `ANTHROPIC_API_KEY`.

## Limites

- Le contrôle porte sur les nombres, pas sur le sens : une interprétation fausse avec des chiffres exacts passe.
- Un nombre arrondi par le modèle (« 1,3 M€ ») est signalé comme non vérifié, même s'il est juste.
- Non testé avec un vrai appel au modèle (pas de clé API sur le poste de développement) : les tests simulent
  le client.
