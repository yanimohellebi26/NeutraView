// En développement, Vite redirige /api vers le backend ; nginx fait de même dans Docker,
// et Vercel sert l'API sur la même origine. VITE_API_URL vise un backend hébergé ailleurs.
import { t } from './texts';

const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(status, detail, retryAfter) {
    super(t.failureText({ status, detail, retryAfter }));
    this.status = status;
  }
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, options);
  } catch {
    throw new ApiError(0);
  }
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) {
    const detail = typeof body?.detail === 'string' ? body.detail : '';
    throw new ApiError(response.ok ? 502 : response.status, detail, Number(response.headers.get('retry-after')));
  }
  return body;
}

const post = (path, data) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });

export const fetchCritics = (title, page) =>
  request(`/critics?${new URLSearchParams({ title, ...(page && { page: page.title, lang: page.lang }) })}`);
export const fetchStatus = () => request('/health');
export const sendReviews = (text) => post('/paste', { text });
export const fetchStory = (film) =>
  request(`/story?${new URLSearchParams({ page: film.article, lang: film.lang, language: t.lang })}`);
export const fetchWishes = (prompt) => post('/suggestions', { prompt, language: t.lang });
