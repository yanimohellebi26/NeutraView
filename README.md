# NeutraView : ce que les critiques disent d'un film, aspect par aspect

> **In English.** Type a film title and see what named critics said about it, aspect by aspect, for or against. Gemini extracts the judgements from the film's Wikipedia article, and the server rejects any quote that is not in the source word for word. On ten films, 1 quote out of 162 was rejected and 4 judgements out of 158 were wrong. That check was done by the AI assistant that wrote the method, with no second reader. [Look up a film](https://neutraview.vercel.app).

**Démo en ligne : [neutraview.vercel.app](https://neutraview.vercel.app)**, sans compte.

> **Mise en ligne en attente (25 décembre 2026).** La démo sert encore l'interface précédente, en français seulement. Celle
> décrite ici, avec sa version anglaise (`/en/`), est dans ce dépôt ; l'hébergeur a refusé le déploiement, quota du jour atteint.

[![CI](https://github.com/yanimohellebi26/NeutraView/actions/workflows/ci.yml/badge.svg)](https://github.com/yanimohellebi26/NeutraView/actions/workflows/ci.yml)

NeutraView lit la section critique d'un film sur Wikipédia et place chaque critique nommé de part et d'autre d'un axe :
contre à gauche, pour à droite, mitigé au milieu, un aspect du film par rangée. En tête, deux citations se répondent, sur le
même aspect quand c'est possible. Un clic sur un nom ouvre la phrase d'où vient son jugement. Chaque citation est comparée
mot pour mot au texte source avant d'être affichée.

![Relevé d'Inception : le titre, une citation contre et une citation pour face à face, puis un bloc par critique de part et d'autre de l'axe, pour chaque aspect](docs/inception.png)

On peut aussi coller ses propres avis (de 2 à 20), ou décrire une envie pour recevoir des idées de films.

## Comment ça marche

1. **Trouver le film.** Recherche sur Wikipédia en anglais, puis en français. Les homonymes sont proposés (*Dune* de 2021
   ou de 1984) ; si aucun film ne porte ce titre, l'application propose des titres proches au lieu de choisir.
2. **Relever les jugements.** Gemini reçoit la section « Critical response » ou « Accueil critique » comme une donnée, et
   rend sous schéma JSON une liste {critique, média, citation, aspect, sens}.
3. **Vérifier.** Le serveur rejette toute citation absente du texte (mêmes mots, même ordre, sans trou) et tout critique
   dont le nom n'est pas dans le paragraphe de la citation. Le texte affiché est celui de la source, pas celui du modèle.
4. **Compter.** Un point est partagé si au moins deux critiques distincts vont dans le même sens. Le résumé est composé de
   ces points, sans second appel au modèle.

L'interface donne le lien vers la révision lue et sa licence (CC BY-SA 4.0). Quand la phrase est celle de Wikipédia et
non celle du critique, elle le dit.

## Mesures

Dix films hors des relevés enregistrés, lus le 23 décembre 2026 : Titanic, The Matrix, Dune, Intouchables, La Haine,
Mad Max: Fury Road, Joker, Le Parrain, Avatar, Portrait de la jeune fille en feu.

| | Résultat |
|---|---|
| Films avec assez de critiques nommés | 9 / 10 (*Intouchables* : aucun critique relevé) |
| Citations rejetées par la vérification | 1 / 162 |
| Jugements faux à la relecture | 4 / 158 |
| Jugements discutables à la relecture | 4 / 158 |

La relecture (sens, aspect, qualité de critique de l'auteur) a été faite par l'assistant IA qui a écrit la méthode, sans second
annotateur : à prendre comme un ordre de grandeur. Elle ne mesure pas les jugements oubliés. Deux des quatre erreurs
viennent d'Alain Juppé, cité à propos de *La Haine* et pris pour un critique. Les annotations sont dans `backend/evaluation/`.
Pour tout relire : `cd backend && python scripts/evaluate_critics.py --quotes`.

## Limites

- Les critiques cités par Wikipédia sont choisis par ses rédacteurs. Le relevé ne dit rien de l'opinion du public, d'où
  l'absence de pourcentage et de note.
- La vérification porte sur les mots de la citation. L'aspect et le sens viennent du modèle, qui peut se tromper et ne rend
  pas exactement la même liste à chaque lecture.
- Les films peu documentés n'ont pas assez de critiques nommés ; l'application le dit.
- Les idées de films (« Une envie ») viennent de la mémoire du modèle et ne sont pas vérifiées.
- Wikimedia limite les clients sans contact : après une rafale, une recherche peut échouer. Renseigner
  `WIKIPEDIA_CONTACT` desserre cette limite.

## Lancer en local

```bash
cp .env.example .env          # puis renseigner VERTEX_API_KEY et VERTEX_PROJECT
docker compose up --build     # http://localhost:3000
```

Sans clé, l'interface montre trois relevés enregistrés (Inception, Parasite, Amélie Poulain), les avis collés sont lus par un
lexique français, et les suggestions se font par mots-clés sur ces trois films.

Sans Docker :

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000

cd frontend && npm ci && npm run dev      # http://localhost:3000, /api est redirigé vers le port 8000
```

| Variable | Défaut | Rôle |
|---|---|---|
| `VERTEX_API_KEY`, `VERTEX_PROJECT` | vides | Gemini par Vertex AI, côté serveur seulement |
| `VERTEX_LOCATION`, `GEMINI_MODEL` | `global`, `gemini-3.5-flash` | Région et modèle |
| `WIKIPEDIA_CONTACT` | vide | URL ou adresse jointe au User-Agent envoyé à Wikipédia |
| `LIMIT_PER_HOUR`, `LIMIT_PER_DAY` | `10`, `100` | Demandes par visiteur et par heure, et en tout par jour |
| `REQUEST_TIMEOUT` | `25` | Délai maximal d'une analyse, en secondes |

Les compteurs vivent en mémoire : sur Vercel, chaque instance a les siens. C'est un frein à l'abus, pas un plafond exact. Les
relevés réussis sont gardés un jour par le CDN, les autres réponses dix minutes.

## API

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/critics?title=Dune` | Relevé d'un film ; `page` et `lang` pour choisir un homonyme |
| `POST` | `/paste` | Même relevé sur des avis collés : `{"text": "..."}`, séparés par une ligne vide. Rien n'est enregistré |
| `GET` | `/story?page=Dune (2021 film)` | Histoire sans spoiler, d'après l'article ; `language=en` pour la lire en anglais |
| `POST` | `/suggestions` | Idées de films : `{"prompt": "...", "language": "fr"}` |
| `GET` | `/`, `/health` | État du service |

Erreurs : 422 (demande à corriger), 429 (quota, avec `Retry-After`), 502 et 504 (Wikipédia ou Gemini), 503 (pas de clé).

## Architecture

```mermaid
flowchart LR
    U[Interface React] -->|/api| A[FastAPI]
    A -->|titre| W[Wikipédia<br/>section critique]
    W --> G[Gemini<br/>jugements en JSON]
    G --> V[Vérification<br/>mot pour mot]
    V --> C[Comptage par aspect<br/>points partagés]
    C --> U
    P[Avis collés] --> G
```

```
api/index.py            fonction Vercel : l'API sous /api
backend/app/
  wikipedia.py          recherche du film, homonymes, section critique
  critics.py            consignes, vérification des citations, comptage, résumé
  llm.py                client Gemini, sortie JSON sous schéma
  limits.py             quotas et cache
  shared_points.py      lexique sans LLM (avis collés sans clé)
  story_summary.py, suggestion.py, demo.py, main.py
backend/evaluation/     relevés des dix films et annotations
frontend/index.html, en/index.html    une page par langue
frontend/src/           App.jsx, Entry.jsx (formulaire), Profile.jsx (citations face à face, blocs), Scale.jsx (critiques
                        par aspect), texts.js (français et anglais), data/readings (relevés enregistrés)
```

## Tests

```bash
cd backend && pytest && ruff check app tests scripts ../api
cd frontend && npm run lint && npm test && npm run build
```

Les tests n'appellent ni Wikipédia ni Gemini. Ils vérifient notamment qu'une citation changée d'un seul mot est rejetée et
qu'une consigne glissée dans un avis collé ne change pas le format de la réponse. La CI lance aussi l'ensemble avec Docker Compose.

Le lexique sans LLM a sa propre évaluation, sur 24 avis fictifs écrits pour le mettre au point (21 points sur 21
vraiment partagés, 62 citations sur 62 justes). Elle ne dit rien de sa précision sur de vrais avis :
`python scripts/evaluate_points.py --quotes`.

## Projet voisin : RAWVIEW

NeutraView et RAWVIEW ([dépôt `review`](https://github.com/yanimohellebi26/review),
[démo en ligne](https://rawview-kappa.vercel.app)) partent de la même idée : réduire l'influence sociale sur les avis
culturels. Ils l'attaquent par les deux bouts :

| | NeutraView (ce dépôt) | RAWVIEW (`review`) |
|---|---|---|
| Côté | Lecture : synthétiser les avis qui existent déjà | Écriture : recueillir des avis sans influence |
| Principe | Jugements de critiques nommés, classés par aspect, citations vérifiées | Noter une œuvre à l'aveugle avant de voir ce qu'en pensent les autres |
| Pile | FastAPI, React, Gemini (Vertex AI) | SvelteKit, FastAPI, PostgreSQL, moteur d'analyse en Python standard |
| État | Fonctionnel : démo et API en ligne, tests, CI, Docker | Fonctionnel : démo et API en ligne, tests, CI, Docker |

### Le même film dans les deux

*Le Vol du grand rapide* (Edwin S. Porter, 1903) est au catalogue de RAWVIEW et a un article sur Wikipédia.

| NeutraView | RAWVIEW |
|---|---|
| ![Le titre du film, « 1 critique cité », et un message : pas assez de critiques nommés pour dégager des points partagés](docs/rapide-neutraview.png) | ![Un extrait du film au mur, des cavaliers dans une forêt, à côté d'un cartel dont le titre, l'auteur et la date sont caviardés](docs/rapide-rawview.png) |
| Donne le titre, puis cherche qui a parlé du film. Une seule voix, un journaliste anonyme du *New York Times*, donc aucun point partagé : l'application le dit et montre les trois jugements trouvés. | Montre un extrait et cache le titre. Le visiteur note avant de savoir ce qu'il a vu, puis compare sa note à celles des autres. |

NeutraView a besoin d'un film dont la critique a parlé, et RAWVIEW d'une œuvre libre de droits qu'il peut montrer. Leurs catalogues
se recoupent donc peu : parmi les films de RAWVIEW essayés, *Le Voyage dans la Lune* n'a donné aucun critique nommé. Relevés du 25 décembre 2026.

Les deux dépôts sont indépendants et ne partagent pas de code.

## Licence

Code sous licence [MIT](LICENSE). Les extraits de Wikipédia (`backend/evaluation/`, `frontend/src/data/readings/`) restent sous
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr) ; chaque relevé contient le lien vers la révision d'origine.
Polices : Archivo et Literata (SIL Open Font License).
