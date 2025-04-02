export async function fetchReviewData(query) {
    try {
      const response = await fetch('/api/search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query,
          max_results: 10,
          min_confidence: 0.5
        })
      });
      
      if (!response.ok) {
        throw new Error(`Erreur API : ${response.status}`);
      }
      
      const data = await response.json();
      return data.reviews;
    } catch (error) {
      console.error("Erreur lors de la récupération des avis :", error);
      throw error;
    }
  }
  