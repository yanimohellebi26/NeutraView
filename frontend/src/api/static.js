// Démo statique (npm run build:static) : rejoue les réponses de l'API exportées par
// backend/scripts/export_static_demo.py, sans backend ni clé. La recherche de titre et
// les suggestions sont un portage de backend/app/demo.py ; static.test.js vérifie
// qu'ils donnent les mêmes résultats que Python (static-parity.json).

export function normalize(text) {
  return text
    .toLowerCase()
    .normalize('NFKD')
    .replace(/\p{M}/gu, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}

export function findFilm(catalog, query) {
  const wanted = normalize(query);
  if (!wanted) return null;
  const namesOf = (film) => [film.id, film.title, ...(film.aliases || [])].map(normalize);
  const exact = catalog.find((film) => namesOf(film).includes(wanted));
  if (exact) return exact;
  if (wanted.length < 3) return null;
  return (
    catalog.find((film) =>
      [film.title, ...(film.aliases || [])]
        .map(normalize)
        .some((name) => name && (name.includes(wanted) || wanted.includes(name))),
    ) || null
  );
}

export function recommend(catalog, prompt, limit = 3) {
  const words = new Set(normalize(prompt).split(' '));
  const scored = catalog.map((film) => {
    const vocabulary = new Set(
      [...(film.genres || []), ...(film.tags || [])].flatMap((value) => normalize(value).split(' ')),
    );
    const score = [...vocabulary].filter((word) => words.has(word)).length;
    return { score, film };
  });
  scored.sort((a, b) => b.score - a.score || (a.film.title < b.film.title ? -1 : a.film.title > b.film.title ? 1 : 0));
  let matches = scored.filter((item) => item.score > 0).map((item) => item.film);
  let analysis = 'Œuvres du catalogue de démo dont les genres ou thèmes recoupent la demande.';
  if (matches.length === 0) {
    analysis = 'Aucun thème du catalogue de démo ne correspond : voici les trois films disponibles.';
    matches = scored.map((item) => item.film);
  }
  return {
    analysis,
    recommendations: matches.slice(0, limit).map((film) => ({
      title: film.title,
      year: String(film.year),
      format: 'film',
      description: film.synopsis,
      platforms: '',
    })),
    justification:
      'Mode démo : correspondance par mots-clés sur trois films. ' +
      'Avec OPENAI_API_KEY, les recommandations sont générées par un LLM.',
    mode: 'demo',
  };
}

class StaticApiError extends Error {}

export function createStaticApi(loadJson) {
  let catalogPromise = null;
  const catalog = () => (catalogPromise ??= loadJson('catalog.json'));

  const resolveFilm = async (encodedTitle) => {
    const title = decodeURIComponent(encodedTitle);
    const film = findFilm(await catalog(), title);
    if (!film) {
      const titles = (await catalog()).map((f) => f.title).join(', ');
      throw new StaticApiError(`« ${title} » n'est pas dans le catalogue de démo. Titres disponibles : ${titles}.`);
    }
    return film;
  };

  return async function staticRequest(path, options = {}) {
    const [route] = path.split('?');
    if (route === '/') return loadJson('status.json');
    if (route === '/films') return loadJson('films.json');
    if (route.startsWith('/search/')) {
      const film = await resolveFilm(route.slice('/search/'.length));
      return loadJson(`search/${film.id}.json`);
    }
    if (route.startsWith('/story/')) {
      const film = await resolveFilm(route.slice('/story/'.length));
      return loadJson(`story/${film.id}.json`);
    }
    if (route === '/suggestions' && options.method === 'POST') {
      const { prompt = '' } = JSON.parse(options.body || '{}');
      if (!prompt.trim()) throw new StaticApiError('La demande est vide.');
      return recommend(await catalog(), prompt);
    }
    throw new StaticApiError(`Route indisponible dans la démo statique : ${route}`);
  };
}
