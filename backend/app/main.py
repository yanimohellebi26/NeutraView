"""API NeutraView : avis agrégés, sentiment, résumé neutre et recommandations."""
import logging
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import config, demo
from .models import Review, SuggestionRequest
from .neutral_summary import NeutralSummaryGenerator
from .scraper import ReviewScraper
from .story_summary import StorySummarizer
from .suggestion import SuggestionGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neutraview")

app = FastAPI(
    title="NeutraView API",
    description="Agrégation d'avis, analyse de sentiment et résumé neutre.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scraper = ReviewScraper()
neutral_summarizer = NeutralSummaryGenerator()
story_summarizer = StorySummarizer(config.OPENAI_API_KEY, config.OPENAI_MODEL)
suggestion_generator = SuggestionGenerator(config.OPENAI_API_KEY, config.OPENAI_MODEL)

_t5 = None


def _abstractive_summary(reviews: List[Review]) -> Optional[Dict]:
    """Résumé T5, seulement si NEUTRAVIEW_USE_T5=1 et requirements-ml.txt installé."""
    global _t5
    if not config.USE_T5 or not reviews:
        return None
    try:
        if _t5 is None:
            from .summarizer import ReviewSummarizer
            _t5 = ReviewSummarizer()
        return _t5.summarize_reviews(reviews)
    except Exception as exc:  # torch absent, modèle introuvable, etc.
        logger.warning("Résumé T5 indisponible : %s", exc)
        return None


@app.get("/")
async def read_root() -> Dict:
    return {
        "message": "Bienvenue sur l'API NeutraView",
        "mode": config.MODE,
        "llm": story_summarizer.available,
        "llm_model": config.OPENAI_MODEL if story_summarizer.available else None,
        "t5": config.USE_T5,
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> Dict:
    return {"status": "ok"}


@app.get("/films")
async def list_demo_films() -> Dict:
    """Titres disponibles hors ligne (mode démo)."""
    return {"mode": config.MODE, "notice": demo.notice(), "films": demo.list_films()}


@app.get("/search/{title}")
async def search_reviews(title: str, max_results: int = 10) -> Dict:
    """Avis, répartition des sentiments et résumé neutre pour un film ou une série."""
    film = None
    if config.MODE == "demo":
        film = demo.find_film(title)
        if film is None:
            titles = ", ".join(f["title"] for f in demo.list_films())
            raise HTTPException(
                status_code=404,
                detail=f"« {title} » n'est pas dans le catalogue de démo. Titres disponibles : {titles}.",
            )
        reviews = demo.reviews_for(film)[:max_results]
    else:
        reviews = await scraper.search_reviews(title, max_results)

    return {
        "query": title,
        "mode": config.MODE,
        "notice": demo.notice() if config.MODE == "demo" else None,
        "film": demo.film_info(film) if film else None,
        "total": len(reviews),
        "reviews": [review.model_dump() for review in reviews],
        "neutral_summary": neutral_summarizer.generate_summary(reviews, film["cast"] if film else ()),
        "abstractive_summary": _abstractive_summary(reviews),
    }


@app.get("/story/{title}")
async def get_story_summary(
    title: str,
    year: Optional[int] = None,
    director: Optional[str] = None,
    genre: Optional[str] = None,
) -> Dict:
    """Présentation de l'œuvre sans spoilers : LLM si une clé est fournie, fiche de démo sinon."""
    film = demo.find_film(title)
    if story_summarizer.available:
        context = {"year": year, "director": director, "genre": genre}
        if film:
            context = {
                "year": year or film["year"],
                "director": director or film["director"],
                "genre": genre or ", ".join(film["genres"]),
            }
        summary = await story_summarizer.generate_summary(
            film["title"] if film else title,
            {key: value for key, value in context.items() if value},
        )
        if "error" not in summary:
            return summary
        logger.warning("Résumé LLM en échec : %s", summary.get("details"))
        if film is None:
            raise HTTPException(status_code=502, detail=summary["error"])

    if film is None:
        raise HTTPException(
            status_code=503,
            detail="Résumé LLM indisponible (OPENAI_API_KEY absente) et titre hors catalogue de démo.",
        )
    return demo.story_from_catalog(film)


@app.post("/suggestions")
async def get_suggestions(request: SuggestionRequest) -> Dict:
    """Recommandations à partir d'une envie : LLM si une clé est fournie, catalogue de démo sinon."""
    if not request.prompt.strip():
        raise HTTPException(status_code=422, detail="La demande est vide.")
    if suggestion_generator.available:
        preferences = {
            key: value
            for key, value in {
                "favorite_genres": request.favorite_genres,
                "available_platforms": request.available_platforms,
                "recent_watched": request.recent_watched,
            }.items()
            if value
        }
        result = await suggestion_generator.generate_recommendations(request.prompt, preferences)
        if "error" not in result:
            return result
        logger.warning("Recommandations LLM en échec : %s", result.get("details"))
    return demo.recommend_from_catalog(request.prompt)


@app.get("/user/{username}")
async def get_user_profile(username: str, source: str = "imdb") -> Dict:
    """Profil d'un auteur d'avis (mode live uniquement)."""
    if config.MODE == "demo":
        raise HTTPException(status_code=404, detail="Profils utilisateurs indisponibles en mode démo.")
    if source == "imdb":
        profile = await scraper.get_user_profile_imdb(username)
    elif source == "senscritique":
        profile = await scraper.get_user_profile_senscritique(username)
    else:
        raise HTTPException(status_code=400, detail="Source non supportée")
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Profil {username!r} introuvable sur {source}")
    return profile.model_dump()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
