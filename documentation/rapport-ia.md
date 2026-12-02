# Brique IA et rapport utilisateur (SCRUM-100)

Principe VALEXIA : le moteur calcule, l'IA interprète, les sources justifient, l'humain décide.

## Fonctionnement

1. `faits_depuis_vue` rassemble les **faits vérifiés** du dossier, déjà mis en forme : scores par exercice et score
   global, recommandation, Confidence Score, tendance et ruptures, alertes du Risk Engine, chiffres clés sur 3 ans,
   EBE retraité, notes des familles, ratios forts et faibles, vérifications prévues.
2. `generer` les envoie au modèle configuré avec des consignes strictes : n'utiliser que ces chiffres, les recopier
   tels quels, ne rien calculer, dire quand une information manque. La réponse est un objet JSON validé
   (Pydantic) : synthèse, interprétation, points de vigilance, questions au cédant, documents à demander,
   prochaines actions. Une réponse invalide est redemandée une fois ; un refus du modèle est affiché.
3. `verifier` extrait tous les nombres du texte et signale ceux qui ne figurent pas dans les faits ; ils sont
   affichés en tête du rapport.
4. `markdown` produit le **rapport utilisateur** (fichier `.md`), distinct du **rapport technique** (interface,
   export CSV des 66 ratios).

## Utilisation

Bouton « Rapport IA » du tableau de bord (API `POST /api/companies/{id}/rapport`).

## Choisir le modèle

N'importe quel fournisseur qui expose l'API « chat completions » compatible OpenAI. Deux variables à définir
avant de lancer l'interface :

```bash
export VALEXIA_LLM_MODEL="fournisseur/modèle"
export VALEXIA_LLM_API_KEY="clé du fournisseur"
```

| Fournisseur | Exemple de `VALEXIA_LLM_MODEL` | Clé |
|---|---|---|
| Anthropic | `anthropic/claude-opus-5-5` | platform.claude.com |
| OpenAI | `openai/gpt-5` | platform.openai.com |
| Mistral | `mistral/mistral-large-latest` | console.mistral.ai |
| Google Gemini | `gemini/gemini-2.5-pro` | aistudio.google.com |
| Groq | `groq/llama-3.3-70b-versatile` | console.groq.com |
| OpenRouter | `openrouter/anthropic/claude-opus-5-5` | openrouter.ai |
| DeepSeek | `deepseek/deepseek-chat` | platform.deepseek.com |
| Ollama (local, gratuit) | `ollama/llama3.1` | aucune |

Autre service compatible : `VALEXIA_LLM_BASE_URL="https://…/v1"` et `VALEXIA_LLM_MODEL="nom-du-modèle"` (sans
préfixe). Le modèle utilisé est indiqué en bas du rapport. La qualité de rédaction dépend du modèle : un petit
modèle local recopie moins bien les chiffres, ce que le contrôle signale.

## Limites

- Le contrôle porte sur les nombres, pas sur le sens : une interprétation fausse avec des chiffres exacts passe.
- Un nombre arrondi par le modèle (« 1,3 M€ ») est signalé comme non vérifié, même s'il est juste.
- Non testé avec un vrai appel au modèle : les tests simulent le client.
