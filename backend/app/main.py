from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv
from .scraper import ReviewScraper
from .story_summary import StorySummarizer
from .suggestion import SuggestionGenerator
from .models import Review, UserProfile

# Chargement des variables d'environnement
load_dotenv()

app = FastAPI(title="NeutraView API")

# Configuration CORS
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:80",
    "http://127.0.0.1:80"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialisation des services
scraper = ReviewScraper()
story_summarizer = StorySummarizer(api_key=os.getenv("OPENAI_API_KEY"))
suggestion_generator = SuggestionGenerator(api_key=os.getenv("OPENAI_API_KEY"))

@app.get("/")
async def read_root():
    return {"message": "Bienvenue sur l'API NeutraView"}

@app.get("/search/{title}")
async def search_reviews(title: str, max_results: int = 10) -> Dict:
    """
    Recherche des avis pour un film/série donné
    """
    try:
        results = await scraper.search_reviews(title, max_results)
        print(f"Search results: {results}")  # Log pour vérifier les résultats
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/story/{title}")
async def get_story_summary(
    title: str,
    year: Optional[int] = None,
    director: Optional[str] = None,
    genre: Optional[str] = None
) -> Dict:
    """
    Génère un résumé de l'histoire sans spoilers
    """
    try:
        additional_context = {}
        if year:
            additional_context["year"] = year
        if director:
            additional_context["director"] = director
        if genre:
            additional_context["genre"] = genre
            
        summary = await story_summarizer.generate_summary(title, additional_context)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/suggestions")
async def get_suggestions(
    prompt: str,
    favorite_genres: Optional[List[str]] = None,
    available_platforms: Optional[List[str]] = None,
    recent_watched: Optional[List[str]] = None
) -> Dict:
    """
    Génère des recommandations basées sur les préférences de l'utilisateur
    """
    try:
        user_preferences = {}
        if favorite_genres:
            user_preferences["favorite_genres"] = favorite_genres
        if available_platforms:
            user_preferences["available_platforms"] = available_platforms
        if recent_watched:
            user_preferences["recent_watched"] = recent_watched
            
        suggestions = await suggestion_generator.generate_recommendations(
            prompt,
            user_preferences
        )
        return suggestions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/user/{username}")
async def get_user_profile(username: str, source: str = "imdb") -> Dict:
    """
    Récupère le profil d'un utilisateur
    """
    try:
        if source == "imdb":
            profile = await scraper.get_user_profile_imdb(username)
        elif source == "senscritique":
            profile = await scraper.get_user_profile_senscritique(username)
        else:
            raise HTTPException(status_code=400, detail="Source non supportée")
            
        return profile
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
