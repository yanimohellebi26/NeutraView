export async function fetchReviewData(query) {
    try {
      const response = await fetch(`http://localhost:8000/search/${query}`);
      
      if (!response.ok) {
        throw new Error(`Erreur API : ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error("Erreur lors de la récupération des avis :", error);
      throw error;
    }
}

export async function fetchStorySummary(title, context = {}) {
    try {
      const queryParams = new URLSearchParams();
      if (context.year) queryParams.append('year', context.year);
      if (context.director) queryParams.append('director', context.director);
      if (context.genre) queryParams.append('genre', context.genre);

      const response = await fetch(`http://localhost:8000/story/${title}?${queryParams.toString()}`);
      
      if (!response.ok) {
        throw new Error(`Erreur API : ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error("Erreur lors de la récupération du résumé :", error);
      throw error;
    }
}
  