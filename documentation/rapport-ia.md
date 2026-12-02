# Brique IA et rapport utilisateur (SCRUM-100)

Principe VALEXIA : le moteur calcule, l'IA interprète, les sources justifient, l'humain décide.

## Fonctionnement

1. `references_depuis_vue` liste les **chiffres citables** des 3 derniers exercices, chacun avec une référence :
   chiffres clés (`CA_2025`, `EBE_2025`, `CAF_2025`...), EBE retraité, ratios (`R02.4_2025` ; ratios P1 sur chaque
   exercice, tous les ratios calculés sur le dernier), scores (`SCORE_2025`, `SCORE_GLOBAL`, `CONFIANCE`) et notes
   de familles (`FAMILLE_R05`). Chaque référence garde sa valeur exacte mise en forme, son exercice, sa clé du
   glossaire et, pour une donnée lue dans la liasse, la page du PDF.
2. `faits_depuis_vue` rassemble le **diagnostic du moteur** : recommandation, score global, Confidence Score,
   **constats**, tendance et ruptures, alertes du Risk Engine, ratios forts et faibles, vérifications prévues. Les
   chiffres y sont cités par leur référence. Les constats (`constats`) sont des comparaisons simples qu'un modèle
   rate ou inverse facilement : EBE négatif mais bénéfice, résultat d'exploitation porté par des reprises de
   provisions, résultat net supérieur au résultat d'exploitation, dette nette négative (trésorerie excédentaire),
   CAF positive mais free cash flow négatif, CAF négative mais free cash flow positif (cash venu de la baisse du
   BFR), chiffre d'affaires en baisse ou en hausse à chaque exercice, capitaux propres négatifs, évolution du score.
3. `generer` envoie le tout au modèle configuré. Consigne principale : **ne jamais écrire un chiffre**, mais le
   citer par sa référence entre doubles accolades (« le CA recule de {{CA_2024}} à {{CA_2025}} »). La réponse est
   un objet JSON validé (Pydantic) : verdict, synthèse, points forts, points de vigilance (gravité critique, majeur
   ou attention), analyse par thème (activité et marges, rentabilité et cash, structure financière, trésorerie et
   BFR, avec le sens de l'évolution), questions au cédant, documents à demander, prochaines actions. Une réponse
   invalide est redemandée une fois ; un refus du modèle est affiché.
4. `verifier` signale les références inconnues et les nombres que le modèle a écrits lui-même : ceux absents des
   faits, et tout montant ou pourcentage écrit en clair, même juste, car il a pu être rattaché à la mauvaise période.
5. L'interface remplace chaque référence par sa valeur exacte ; `markdown` fait de même pour le fichier.

## Utilisation

Bouton « Rapport IA » du tableau de bord (API `POST /api/companies/{id}/rapport`). Le rapport s'ouvre d'abord
dans une fenêtre :

- en tête, le verdict et la synthèse, avec le score global, la recommandation du moteur et le Confidence Score ;
- les points forts et les points de vigilance, classés par gravité ;
- l'analyse par thème, avec le sens de l'évolution ;
- « Préparer la suite » : questions au cédant, documents à demander et actions, à cocher au fil de l'audit.

**Chaque chiffre est cliquable** : sa définition, son appréciation pour un ratio, et sa source.

- Une donnée de la liasse renvoie à sa ligne (2052 FL...) et s'ouvre surlignée dans le PDF (« Voir dans le PDF »).
- Un agrégat (EBE, CAF, dette nette...) ou un ratio montre son calcul pour cet exercice, ligne par ligne. Chaque
  ligne de liasse s'ouvre dans son PDF ; le détail complet du ratio est à un clic.

Le rapport se télécharge ensuite **en PDF** (« Télécharger le PDF », `POST /api/companies/{id}/rapport/pdf`,
`module_rapport/pdf.py`, sans nouvel appel au modèle) ou en Markdown. Le PDF reprend la même structure, ajoute un
tableau des chiffres clés et une annexe « Sources des chiffres » : chaque chiffre du texte est un lien vers sa ligne,
qui donne la ligne de la liasse et la page de chaque PDF d'origine, ou le calcul. Sommaire dans le panneau latéral
du lecteur, pages numérotées. Il est gardé le temps de la
session : rouvrir la fenêtre ne relance pas d'appel ; « Régénérer » en relance un.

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
| Groq | `groq/openai/gpt-oss-120b` | console.groq.com |
| OpenRouter | `openrouter/anthropic/claude-opus-5-5` | openrouter.ai |
| DeepSeek | `deepseek/deepseek-chat` | platform.deepseek.com |
| Ollama (local, gratuit) | `ollama/llama3.1` | aucune |

Autre service compatible : `VALEXIA_LLM_BASE_URL="https://…/v1"` et `VALEXIA_LLM_MODEL="nom-du-modèle"` (sans
préfixe). Le modèle utilisé est indiqué en bas du rapport. La qualité de rédaction dépend du modèle : un petit
modèle local suit moins bien la consigne de citation, ce que le contrôle signale.

## Limites

- Le contrôle porte sur les chiffres, pas sur le sens : une interprétation fausse avec des chiffres exacts passe.
- Un nombre que le modèle écrit lui-même au lieu de le citer (« 1,3 M€ ») est signalé comme non vérifié, même
  s'il est juste.
- Testé avec Groq (`groq/openai/gpt-oss-120b`) sur ENTREPRISE-B et ENTREPRISE-A ; les tests automatiques simulent le client.
- Offre gratuite de Groq : 8 000 jetons par minute, soit un rapport par minute environ (une demande en entrée fait
  environ 5 000 jetons). Au-delà, l'interface demande d'attendre une minute.
