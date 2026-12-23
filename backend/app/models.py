from typing import Optional

from pydantic import BaseModel, Field


class Review(BaseModel):
    """Avis en texte libre : corpus de démonstration, ou avis collés par l'utilisateur."""

    title: str = ""
    content: str = ""
    author: str = "Anonyme"
    source: str = "inconnue"
    rating: Optional[float] = None
    rating_scale: float = 10.0


class PastedReviews(BaseModel):
    text: str
    title: str = Field(default="", max_length=120)


class SuggestionRequest(BaseModel):
    prompt: str = Field(max_length=500)
