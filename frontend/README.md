# NeutraView : interface

Interface React (Vite, CSS sans bibliothèque de composants) de [NeutraView](../README.md).

```bash
npm ci
npm run dev      # http://localhost:3000, /api est redirigé vers le backend (port 8000)
npm run lint
npm test         # placement des jugements sur l'axe, contrôle des relevés enregistrés
npm run build
```

| Fichier | Contenu |
|---|---|
| `src/App.jsx` | états de la page : relevé, attente, homonymes, trop peu de critiques, erreurs, idées de films |
| `src/Entry.jsx` | formulaire : un titre, des avis à coller, une envie |
| `src/Scale.jsx` | l'axe, les rangées par aspect, les citations |
| `src/reading.js` | fonctions pures sur un relevé |
| `src/data/readings/` | trois relevés enregistrés, affichés à l'ouverture et en cas de panne ; régénérés par `backend/scripts/read_films.py record` |
