# NeutraView — Avis Culturels sans Biais

Plateforme d'analyse de films et séries qui agrège des avis, applique une **analyse de sentiment IA** et génère un **résumé neutre et objectif** — sans spoilers, sans influence sociale.

## Fonctionnalités

- **Recherche d'œuvre** : entrer un titre (ex : "Inception") → résumé IA enrichi
- **Analyse de sentiments** : % positif/négatif via BERT / TextBlob
- **Résumé neutre** : synthèse des points clés sans émotion ni spoiler
- **"Trouve ton histoire"** : chatbot IA qui recommande films/livres/animes à partir d'une idée
- **Profil utilisateur** : style et ton détectés à partir des avis passés

## Architecture

```
projet/
├── backend/
│   ├── main.py              # FastAPI – /search, /suggest
│   ├── sentiment.py         # BERT / TextBlob
│   ├── summarizer.py        # Résumé général des avis
│   ├── story_summary.py     # Résumé enrichi (sans spoil) via OpenAI
│   ├── suggestion.py        # Recommandations IA
│   ├── neutral_summary.py   # Avis neutre + profil utilisateur
│   ├── user_profile.py      # Analyse de profil
│   ├── scraper.py / scrapers.py
│   ├── models.py            # Schémas Pydantic
│   └── requirements.txt
│
├── frontend/
│   ├── SearchBar.jsx
│   ├── ReviewResult.jsx
│   ├── SuggestionChat.jsx
│   ├── reviewApi.js / suggestApi.js
│   └── package.json
│
└── docker-compose.yml
```

## Lancer le projet

```bash
# Avec Docker
docker-compose up --build

# Sans Docker
# Backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
npm install
npm run dev
```

## API

| Endpoint | Description |
|----------|-------------|
| `GET /search?q=Inception` | Avis + analyse sentiment + résumé neutre |
| `GET /suggest?q=héros devient méchant` | Recommandations IA |

## Technologies

`Python` · `FastAPI` · `React` · `Vite` · `BERT` · `OpenAI` · `Docker` · Scraping
# |------------------------|------------------------------|
# |  -> "Inception"        | -> Résumé IA, % Positif/Négatif |
# |                        | -> Avis positifs & négatifs   |
# |                        | -> Avis neutre (objectif)     |
# |                        | -> Résumé intelligent (sans spoil) |
# --------------------------------------------------------
#              |                            
#              v                            
#        Appelle FastAPI (http://localhost:8000/search?q=Inception)

# Nouvelle Page : "Trouve ton histoire"
# --------------------------------------------------------
# |   ChatBox IA (React)                                   |
# |--------------------------------------------------------|
# | "J’aimerais une histoire où un héros devient méchant"  |
# | -> Propositions de films / mangas / livres similaires  |
# --------------------------------------------------------
#              |
#              v
#    Appelle FastAPI (/suggest?q=héros devient méchant)

# BACK-END (FastAPI)
# --------------------------------------------------------
# /search Endpoint
#   |
#   |---> fetch_reviews_from_sources(title)
#         |__ IMDb API / Scraper
#         |__ SensCritique Scraper
#
#   |---> analyze_sentiments(list_of_reviews)
#         |__ BERT / TextBlob → labels Positif/Negatif
#
#   |---> summarize_reviews(list_of_reviews)
#         |__ T5 / BART → résumé général des avis
#
#   |---> build_user_profile_from_reviews(user_id)
#         |__ Récupérer d'autres avis de l'auteur (si accessibles)
#         |__ Analyser : ton global, style, exigences, goûts dominants
#         |__ Créer un profil psychologique (bienveillant, critique, exigeant...)
#
#   |---> generate_neutral_summary(list_of_reviews, user_profiles)
#         |__ Appel à OpenAI :
#             - Identifier les points mentionnés par plusieurs personnes
#             - Éliminer l'émotion et la subjectivité
#             - Représenter les éléments clés (ex : 80% mentionnent X...)
#             - Ajuster l'équilibre du résumé selon le profil psychologique dominant
#
#   |---> summarize_story_without_spoilers(title)
#         |__ Appel à l'API OpenAI avec prompt personnalisé :
#             - Résumé général de l'histoire (sans spoil)
#             - Ce que transmettent les personnages
#             - Impact social ou culturel de l'œuvre
#             - Leçons et conseils pour le visionnage
#             - Infos sur le créateur/producteur si connu
#             - Ton engageant et informatif qui donne envie de lire
#
# /suggest Endpoint
#   |
#   |---> generate_recommendations_from_prompt(prompt)
#         |__ Appel à l'API OpenAI avec prompt personnalisé :
#             - Analyser le type d’histoire voulue
#             - Proposer 3-5 œuvres (films, livres, animes) similaires
#             - Donner une courte description de chaque proposition
#             - Citer les plateformes si possible (Netflix, Crunchyroll...)
#
#   |---> return JSON
#         {
#            "positive_percent": 72,
#            "summary": "La majorité adore le scénario...",
#            "positive_reviews": [...],
#            "negative_reviews": [...],
#            "neutral_summary": "La majorité s'accorde sur le rythme lent mais maîtrisé, un style visuel soigné, et une bande sonore immersive.",
#            "story_summary": "Une plongée captivante dans les rêves et la psyché humaine, portée par des personnages profonds et une réalisation signée Christopher Nolan. Une œuvre qui pousse à réfléchir tout en divertissant, sans jamais révéler ses secrets."
#         }
#
# --------------------------------------------------------
#              |
#              v
#        Données stockées dans MongoDB (optionnel)


# Arborescence du projet :

project-root/
│
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint
│   │   ├── sentiment.py           # Analyse de sentiments
│   │   ├── summarizer.py          # Résumé IA des avis
│   │   ├── story_summary.py       # Résumé enrichi (sans spoiler) via OpenAI
│   │   ├── suggestion.py          # Recommandations IA à partir d’une idée
│   │   ├── neutral_summary.py     # Avis neutre généré via OpenAI avec profil utilisateur
│   │   ├── user_profile.py        # Analyse de profil utilisateur avancée
│   │   ├── scraper.py             # Scraping/API externe
│   │   └── models.py              # Schémas de données (Pydantic)
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.js
│   │   ├── components/
│   │   │   ├── SearchBar.jsx
│   │   │   ├── ReviewResult.jsx
│   │   │   └── SuggestionChat.jsx  # Composant pour "Trouve ton histoire"
│   │   └── api/
│   │       ├── reviewApi.js       # Appel à l’API /search
│   │       └── suggestApi.js      # Appel à l’API /suggest
│   └── package.json
│
├── docker-compose.yml            # Pour lancer front + back ensemble
└── README.md


# Dockerfile (backend/app/Dockerfile)
FROM python:3.10
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# docker-compose.yml
version: '3'
services:
  backend:
    build: ./backend/app
    ports:
      - "8000:8000"
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
