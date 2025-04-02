export async function fetchSuggestions(prompt, preferences = {}) {
    try {
      const response = await fetch('http://localhost:8000/suggestions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          prompt,
          favorite_genres: preferences.favorite_genres || [],
          available_platforms: preferences.available_platforms || [],
          recent_watched: preferences.recent_watched || []
        })
      });
      
      if (!response.ok) {
        throw new Error(`Erreur API : ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error("Erreur lors de la récupération des suggestions :", error);
      throw error;
    }
}
