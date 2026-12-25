from typing import Literal, Optional

from pydantic import BaseModel, Field

Language = Literal["fr", "en"]  # langue des textes rédigés par le modèle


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
    language: Language = "fr"
