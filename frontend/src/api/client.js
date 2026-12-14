import { createStaticApi } from './static';

// En développement, Vite redirige /api vers le backend (vite.config.js) ;
// en production, nginx fait de même (nginx.conf). VITE_API_URL permet de
// pointer vers un backend hébergé ailleurs.
export const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');

// Démo statique (npm run build:static) : réponses exportées dans public/demo-api.
export const STATIC_DEMO = import.meta.env.VITE_STATIC_DEMO === '1';

const staticRequest = STATIC_DEMO
  ? createStaticApi(async (name) => {
      const response = await fetch(`${import.meta.env.BASE_URL}demo-api/${name}`);
      if (!response.ok) throw new Error(`Démo statique : ${name} introuvable`);
      return response.json();
    })
  : null;

export async function apiRequest(path, options = {}) {
  if (staticRequest) return staticRequest(path, options);

  const response = await fetch(`${API_BASE}${path}`, options);
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    const detail = payload && typeof payload.detail === 'string' ? payload.detail : null;
    throw new Error(detail || `Erreur API : ${response.status}`);
  }
  return payload;
}
