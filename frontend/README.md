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
| `index.html`, `en/index.html` | la page en français et la page en anglais, avec leurs balises de partage |
| `src/App.jsx` | états de la page : relevé, attente, homonymes, trop peu de critiques, erreurs, idées de films |
| `src/Entry.jsx` | formulaire : un titre, des avis à coller, une envie |
| `src/Profile.jsx` | les deux citations face à face et le profil du film, un bloc par critique |
| `src/Scale.jsx` | les critiques par aspect, de part et d'autre de l'axe, et leurs citations |
| `src/texts.js` | tous les textes, en français et en anglais ; un test vérifie qu'il n'en manque aucun |
| `src/reading.js` | fonctions pures sur un relevé |
| `src/data/readings/` | trois relevés enregistrés, affichés à l'ouverture et en cas de panne ; régénérés par `backend/scripts/read_films.py record` |
