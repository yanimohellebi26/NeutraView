# NeutraView — frontend

Interface React (Vite, MUI) de [NeutraView](../README.md) : recherche d'un film, répartition des sentiments, points
partagés avec leurs citations, histoire sans spoiler et suggestions.

## Commandes

Node 20 ou plus.

```bash
npm ci
npm run dev            # http://localhost:3000, /api est redirigé vers le backend (port 8000)
npm run lint
npm test               # parité JS/Python et contrôle de l'export de la démo statique
npm run build          # version servie par nginx, avec le backend
npm run build:static   # démo sans backend (neutraview.vercel.app)
```

## Deux façons d'obtenir les données

- **Avec le backend** (`dev`, `build`) : `src/api/client.js` appelle l'API sous `/api`.
- **Démo statique** (`build:static`, réglages dans `.env.static`) : `src/api/static.js` rejoue les réponses exportées
  dans `public/demo-api/`. Ces fichiers sont générés par `backend/scripts/export_static_demo.py` ; ne pas les
  modifier à la main, la CI vérifie qu'ils sont à jour.

## Organisation

| Dossier | Contenu |
|---|---|
| `src/api/` | client HTTP, démo statique et ses tests |
| `src/components/` | `SearchBar`, `NeutralSummary`, `SentimentBar`, `SharedPoints`, `ReviewResult`, `StorySummary`, `SuggestionChat` |
| `public/demo-api/` | réponses exportées du backend |
| `scripts/screenshots.mjs` | captures du README |
