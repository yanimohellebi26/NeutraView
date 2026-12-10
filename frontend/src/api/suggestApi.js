import { apiRequest } from './client';

export function fetchSuggestions(prompt, preferences = {}) {
  return apiRequest('/suggestions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      prompt,
      favorite_genres: preferences.favorite_genres || [],
      available_platforms: preferences.available_platforms || [],
      recent_watched: preferences.recent_watched || [],
    }),
  });
}
