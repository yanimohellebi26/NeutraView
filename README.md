# NeutraView — ce que disent les avis, sans le bruit

**Démo en ligne : [neutraview.vercel.app](https://neutraview.vercel.app)** — sans compte ni clé API ; version
statique qui rejoue les réponses du backend sur les trois films de démo (Inception, Parasite, Amélie).

[![CI](https://github.com/yanimohellebi26/NeutraView/actions/workflows/ci.yml/badge.svg)](https://github.com/yanimohellebi26/NeutraView/actions/workflows/ci.yml)

Pour un film, NeutraView rassemble les avis, mesure leur répartition (positif, neutre, négatif), extrait les
points que plusieurs avis partagent et présente l'œuvre sans spoiler. Un assistant propose aussi des œuvres à
partir d'une envie décrite en une phrase.

Backend FastAPI, frontend React (Vite, MUI), LLM OpenAI optionnel, le tout lancé par Docker Compose.

![Recherche « Inception » en mode démo : fiche du film, répartition des sentiments, points appréciés et critiqués par plusieurs avis avec leurs citations, mots-clés récurrents](docs/search-inception.png)

<details>
<summary>Autres écrans : l'histoire sans spoiler, les suggestions</summary>

![Onglet Histoire : présentation sans spoiler (fiche de démo, sans LLM)](docs/story-inception.png)

![Onglet Suggestions : recommandations à partir d'une envie (mode démo, par mots-clés)](docs/suggestions.png)

</details>

Captures du mode démo, sans clé API. Pour les régénérer, l'application étant lancée :
`cd frontend && npm install --no-save playwright-core && node scripts/screenshots.mjs` (utilise le Chrome installé).

## Démarrage rapide

```bash
docker compose up --build
# puis ouvrir http://localhost:3000
```

Aucune clé n'est nécessaire : par défaut, l'application tourne en **mode démo** sur un petit catalogue embarqué
(Inception, Parasite, Le Fabuleux Destin d'Amélie Poulain). Pour activer le LLM, copier `.env.example` en
`.env` et renseigner `OPENAI_API_KEY` (voir [Configuration](#configuration)).

> Les avis du mode démo sont **fictifs** : ils ont été rédigés pour la démonstration et sont signalés comme tels
> dans l'API et dans l'interface. Les fiches des films (année, réalisation, synopsis) sont factuelles.

## Démo statique, sans backend

Pour héberger une démo gratuite et sans clé, le frontend peut aussi se construire en site 100 % statique qui
**rejoue des réponses réelles du backend** (mode démo), exportées en JSON :

```bash
cd backend && python scripts/export_static_demo.py   # régénère frontend/public/demo-api (déjà versionné)
cd ../frontend && npm ci && npm run build:static      # site statique dans frontend/dist
```

La recherche de titre et les suggestions par mots-clés sont portées en JavaScript (`src/api/static.js`) ; un
test (`npm test`) vérifie qu'elles donnent les mêmes résultats que la version Python, et la CI vérifie que
l'export est à jour. L'interface signale ce mode (« réponses pré-calculées par le backend »).

Hébergement : cette démo est en ligne sur [neutraview.vercel.app](https://neutraview.vercel.app), déployée
avec `frontend/vercel.json` (répertoire racine `frontend`, build `npm run build:static`, sortie `dist`). Tout
hébergeur de fichiers statiques convient.

## Ce que fait l'application

| Fonction | Comment | Sans clé API |
|---|---|---|
| Avis d'un film | Mode démo : catalogue JSON embarqué. Mode live : scraping IMDb et SensCritique (hors service, voir [Limites](#limites)) | oui |
| Sentiment par avis | Déduit de la note : ≥ 70 % de l'échelle positif, ≤ 40 % négatif, neutre entre les deux. Sans note : lexique ; si le lexique ne reconnaît rien, l'avis est « indéterminé » et compté hors répartition | oui |
| Résumé neutre | Répartition des sentiments, [points partagés](#points-partagés) par au moins deux avis avec citations, mots-clés récurrents | oui |
| L'histoire sans spoiler | LLM (OpenAI, `gpt-4o-mini` par défaut) avec un prompt structuré en cinq sections | fiche factuelle du catalogue |
| « Trouve ton histoire » | LLM avec réponse JSON (titre, année, format, plateformes) | correspondance par mots-clés sur le catalogue de démo |
| Résumé abstractif (optionnel) | T5 (`t5-base`) si `NEUTRAVIEW_USE_T5=1` et `requirements-ml.txt` installé ; non couvert par les tests (torch absent de la CI) | — |

L'interface indique toujours le mode utilisé (démo ou live, avec ou sans LLM).

### Points partagés

Un point est un aspect du film (scénario, musique, personnages, fin…) jugé dans le même sens par **au moins deux
avis distincts**. Chaque phrase est découpée en propositions, rattachées à un aspect et à un jugement par un
lexique qui tient compte des négations ; les avis sont ensuite comptés. Chaque point affiche le nombre d'avis pour
et contre et les phrases d'origine. Éloges et critiques ont la même place. Tout est déterministe et sans LLM
(`backend/app/shared_points.py`).

Relecture des points affichés sur les trois films de démo, phrase par phrase :

| | Ancienne méthode (phrases ayant deux mots en commun avec d'autres avis) | Méthode actuelle |
|---|---|---|
| Jugements présentés comme partagés et qui le sont vraiment | 26 / 30 | 21 / 21 |
| Citations qui soutiennent leur point | pas de citation | 62 / 62 |

**Ces chiffres ne disent rien de la précision sur de vrais avis.** Ils portent sur 24 avis fictifs, le lexique a été
écrit en ayant ces avis sous les yeux, et la relecture a été faite par l'assistant IA qui a écrit la méthode, sans
second annotateur. La méthode manque aussi trois points relevés à la lecture, comme la maison de *Parasite*, faute
d'aspect correspondant. Annotations dans `backend/evaluation/shared_points.json` ; pour refaire le calcul et relire
les citations : `cd backend && python scripts/evaluate_points.py --quotes`.

## Configuration

Toutes les variables sont optionnelles ; la liste complète est dans [`.env.example`](.env.example).

| Variable | Défaut | Rôle |
|---|---|---|
| `OPENAI_API_KEY` | vide | Active le LLM pour l'histoire et les recommandations |
| `OPENAI_MODEL` | `gpt-4o-mini` | Modèle OpenAI utilisé |
| `NEUTRAVIEW_MODE` | `demo` | `demo` (catalogue embarqué) ou `live` (scraping) |
| `NEUTRAVIEW_USE_T5` | `0` | Résumé abstractif T5, en local uniquement (l'image Docker n'embarque pas torch) |
| `FRONTEND_PORT`, `BACKEND_PORT` | `3000`, `8000` | Ports publiés par Docker Compose |

## Développement sans Docker

```bash
# Backend (Python 3.10+)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000     # documentation interactive : http://localhost:8000/docs

# Frontend (Node 20+), dans un autre terminal
cd frontend
npm ci
npm run dev                                   # http://localhost:3000, /api est redirigé vers le port 8000
```

Dépendances optionnelles du backend :

- `requirements-ml.txt` : torch, transformers et sentencepiece pour le résumé T5 (plusieurs Go) ;
- `requirements-scraping.txt` : Playwright pour SensCritique et Babelio, puis `playwright install chromium`.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest                      # tests hors ligne : API, sentiment, résumé neutre, parsing des scrapers, LLM simulé
ruff check app tests        # lint

cd ../frontend
npm ci
npm run lint && npm test && npm run build    # npm test : parité JS/Python de la démo statique
```

Les tests de scraping utilisent du HTML figé et un client LLM simulé : ils ne font aucun appel réseau. Deux tests
interrogent les vrais sites ; ils sont désactivés par défaut :

```bash
NEUTRAVIEW_LIVE_TESTS=1 pytest -m live
```

La CI GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) enchaîne trois jobs : ruff, pytest et fraîcheur de
l'export statique pour le backend ; eslint, tests, build et build statique pour le frontend ; puis
`docker compose up` suivi d'un parcours complet via le proxy nginx.

## API

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/` | Mode courant, LLM disponible ou non |
| `GET` | `/health` | Sonde de santé (utilisée par Docker) |
| `GET` | `/films` | Titres du catalogue de démo |
| `GET` | `/search/{titre}?max_results=10` | Avis (sources alternées, dans l'ordre de chaque site), répartition des sentiments, résumé neutre |
| `GET` | `/story/{titre}` | Présentation sans spoiler (LLM ou fiche de démo) |
| `POST` | `/suggestions` | Recommandations ; corps `{"prompt": "..."}` |
| `GET` | `/user/{pseudo}?source=imdb` | Profil d'un auteur d'avis (mode live uniquement) |

Derrière Docker, le frontend appelle l'API sous `/api/...` (proxy nginx).

## Architecture

```mermaid
flowchart LR
    U[Navigateur] -->|/| N[nginx<br/>build React]
    N -->|/api/*| A[FastAPI]
    A -->|mode démo| D[(demo_films.json<br/>avis fictifs)]
    A -->|mode live| S[Scrapers<br/>IMDb, SensCritique]
    A --> SE[Sentiment<br/>note, sinon lexique]
    SE --> R[Résumé neutre<br/>points partagés]
    A -.->|si OPENAI_API_KEY| O[OpenAI<br/>histoire, suggestions]
    A -.->|si NEUTRAVIEW_USE_T5| T[T5<br/>résumé abstractif]
```

```
backend/
  app/
    main.py             routes FastAPI
    config.py           variables d'environnement
    demo.py             catalogue de démo, recherche de titre, repli sans LLM
    data/demo_films.json
    sentiment.py        sentiment à partir de la note, sinon du lexique
    lexicon.py          mots de jugement et négations
    shared_points.py    points partagés par aspect et par jugement
    neutral_summary.py  résumé neutre
    story_summary.py    présentation sans spoiler (OpenAI)
    suggestion.py       recommandations (OpenAI, réponse JSON)
    summarizer.py       résumé abstractif T5 (optionnel)
    scraper.py          IMDb et SensCritique (mode live)
    scrapers.py         Babelio (expérimental, non branché sur l'API)
    user_profile.py     profil d'auteur d'avis (expérimental)
  scripts/
    export_static_demo.py  export des réponses pour la démo statique
    evaluate_points.py     points partagés comparés à la relecture manuelle
  evaluation/           annotations de cette relecture
  tests/
frontend/
  public/demo-api/      réponses exportées (démo statique)
  scripts/screenshots.mjs  captures du README
  src/
    App.jsx
    api/                client HTTP (/api) et démo statique (static.js)
    components/         recherche, résumé neutre, barre de sentiments, avis, histoire, suggestions
docker-compose.yml      backend + frontend (nginx)
```

## Limites

- **Le mode live ne renvoie aujourd'hui aucun avis.** Vérifié en décembre 2026 : IMDb répond aux requêtes HTTP
  simples par une page anti-robot (HTTP 202), et SensCritique est devenu une application Next.js dont le HTML ne
  contient plus les sélecteurs `.elco-*` du scraper. Chaque source en échec est ignorée sans faire tomber l'API.
  C'est la raison d'être du mode démo ; le code de scraping reste testé sur du HTML figé.
- **Le sentiment vient de la note**, pas d'un modèle de langue. Le lexique qui classe les avis sans note est
  rudimentaire et sa précision sur de vrais avis n'est pas mesurée : l'API indique la méthode de chaque avis
  (`sentiment_source`) et l'interface dit combien d'avis ont été classés d'après leur texte. Les avis du mode démo
  ont tous une note.
- **Les points partagés dépendent d'un lexique** : un aspect ou une tournure qu'il ne connaît pas est ignoré, et
  l'ironie lui échappe. Les nombres d'avis pour et contre sont donc des minimums.
- **Le catalogue de démo compte trois films** et ses avis sont fictifs.

## Projet voisin : RAWVIEW

NeutraView et RAWVIEW ([dépôt `review`](https://github.com/yanimohellebi26/review),
[démo en ligne](https://rawview-kappa.vercel.app)) partent de la même idée : réduire l'influence sociale sur les avis
culturels. Ils l'attaquent par les deux bouts :

| | NeutraView (ce dépôt) | RAWVIEW (`review`) |
|---|---|---|
| Côté | Lecture : synthétiser les avis qui existent déjà | Écriture : recueillir des avis sans influence |
| Principe | Répartition des sentiments, points partagés, résumé neutre | Noter une œuvre à l'aveugle avant de voir ce qu'en pensent les autres |
| Pile | FastAPI, React, OpenAI (optionnel) | SvelteKit, FastAPI, PostgreSQL, moteur d'analyse en Python standard |
| État | Fonctionnel : démo statique en ligne, tests, CI, Docker | Fonctionnel : démo et API en ligne, tests, CI, Docker |

Les deux dépôts sont indépendants et ne partagent pas de code.

## Technologies

`Python` · `FastAPI` · `Pydantic` · `OpenAI API` · `BeautifulSoup` · `aiohttp` · `React` · `Vite` · `MUI` ·
`Docker Compose` · `nginx` · `pytest` · `ruff` · optionnel : `T5 (transformers, torch)`, `Playwright`

## Licence

[MIT](LICENSE). Les avis du catalogue de démo sont fictifs et ont été rédigés pour ce projet.
