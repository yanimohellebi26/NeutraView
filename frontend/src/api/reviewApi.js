import { apiRequest } from './client';

export function fetchStatus() {
  return apiRequest('/');
}

export function fetchDemoFilms() {
  return apiRequest('/films');
}

export function fetchReviewData(query) {
  return apiRequest(`/search/${encodeURIComponent(query)}`);
}

export function fetchStorySummary(title, context = {}) {
  const params = new URLSearchParams();
  if (context.year) params.append('year', context.year);
  if (context.director) params.append('director', context.director);
  if (context.genre) params.append('genre', context.genre);
  const suffix = params.toString() ? `?${params}` : '';
  return apiRequest(`/story/${encodeURIComponent(title)}${suffix}`);
}
