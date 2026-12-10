// En développement, Vite redirige /api vers le backend (vite.config.js) ;
// en production, nginx fait de même (nginx.conf). VITE_API_URL permet de
// pointer vers un backend hébergé ailleurs.
export const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');

export async function apiRequest(path, options = {}) {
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
