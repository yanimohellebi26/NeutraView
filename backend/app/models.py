from typing import List, Optional

from pydantic import BaseModel


class Review(BaseModel):
    """Avis utilisateur, quelle que soit la source (IMDb, SensCritique, Babelio, démo)."""

    title: str = "Avis sans titre"
    content: str = ""
    author: str = "Anonyme"
    source: str = "inconnue"
    date: Optional[str] = None
    url: Optional[str] = None
    rating: Optional[float] = None
    rating_scale: float = 10.0
    sentiment: str = "indéterminé"
    sentiment_source: str = "aucune"  # « note », « lexique » ou « aucune »
    confidence: float = 0.0


class UserProfile(BaseModel):
    username: str
    source: str
    total_reviews: int
    average_rating: float
    sentiment_distribution: dict
    favorite_genres: List[str]
    review_history: List[Review]
    personality_traits: dict


class SuggestionRequest(BaseModel):
    prompt: str
    favorite_genres: List[str] = []
    available_platforms: List[str] = []
    recent_watched: List[str] = []
