"""Mode démo : catalogue embarqué d'avis FICTIFS, sans réseau ni clé API.

Les fiches (année, réalisation, synopsis) sont factuelles ; les avis ont été
rédigés pour la démonstration et sont signalés comme tels dans l'API et l'UI.
"""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from .models import Review
from .sentiment import sentiment_from_rating

DATA_FILE = Path(__file__).parent / "data" / "demo_films.json"
DEMO_SOURCE = "Démo (avis fictifs)"


def normalize(text: str) -> str:
    """Minuscules, sans accents ni ponctuation : « Amélie » == « amelie »."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", text).strip()


@lru_cache(maxsize=1)
def _catalog() -> Dict:
    with DATA_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)


def notice() -> str:
    return _catalog()["_notice"]


def catalog() -> List[Dict]:
    """Fiches complètes du catalogue, sans les avis."""
    return [film_info(film) for film in _catalog()["films"]]


def list_films() -> List[Dict]:
    return [
        {"id": f["id"], "title": f["title"], "year": f["year"], "genres": f["genres"]}
        for f in _catalog()["films"]
    ]


def find_film(query: str) -> Optional[Dict]:
    """Retrouve un film par identifiant, titre ou alias (insensible aux accents)."""
    wanted = normalize(query)
    if not wanted:
        return None
    for film in _catalog()["films"]:
        names = {normalize(film["id"]), normalize(film["title"])}
        names.update(normalize(alias) for alias in film.get("aliases", []))
        if wanted in names:
            return film
    # Correspondance partielle : « amelie poulain » retrouve le titre complet
    if len(wanted) < 3:
        return None
    for film in _catalog()["films"]:
        names = [normalize(film["title"])] + [normalize(a) for a in film.get("aliases", [])]
        if any(name and (wanted in name or name in wanted) for name in names):
            return film
    return None


def film_info(film: Dict) -> Dict:
    """Fiche publique du film (sans les avis)."""
    return {key: value for key, value in film.items() if key != "reviews"}


def reviews_for(film: Dict) -> List[Review]:
    reviews = []
    for raw in film["reviews"]:
        rated = sentiment_from_rating(raw.get("rating"), 10.0)
        reviews.append(Review(
            title=raw.get("title", "Avis sans titre"),
            content=raw.get("content", ""),
            author=raw.get("author", "Anonyme"),
            source=DEMO_SOURCE,
            rating=raw.get("rating"),
            rating_scale=10.0,
            sentiment=rated["sentiment"] if rated else "neutre",
            confidence=rated["confidence"] if rated else 0.0,
        ))
    return reviews


def story_from_catalog(film: Dict) -> Dict:
    """Fiche « histoire » sans LLM : synopsis factuel et informations de production."""
    return {
        "general_summary": film["synopsis"],
        "character_analysis": "Distribution principale : " + ", ".join(film.get("cast", [])) + ".",
        "impact": "",
        "viewing_guide": "Genres : " + ", ".join(film.get("genres", [])) + ".",
        "additional_info": f"Réalisé par {film['director']}, sorti en {film['year']}.",
        "mode": "demo",
    }


def recommend_from_catalog(prompt: str, limit: int = 3) -> Dict:
    """Recommandations sans LLM : recouvrement de mots-clés avec le catalogue de démo."""
    words = set(normalize(prompt).split())
    scored = []
    for film in _catalog()["films"]:
        vocabulary = set()
        for field in ("genres", "tags"):
            for value in film.get(field, []):
                vocabulary.update(normalize(value).split())
        score = len(words & vocabulary)
        scored.append((score, film))
    scored.sort(key=lambda item: (-item[0], item[1]["title"]))
    matches = [film for score, film in scored if score > 0][:limit]
    if matches:
        analysis = "Œuvres du catalogue de démo dont les genres ou thèmes recoupent la demande."
    else:
        analysis = "Aucun thème du catalogue de démo ne correspond : voici les trois films disponibles."
        matches = [film for _, film in scored][:limit]
    return {
        "analysis": analysis,
        "recommendations": [
            {
                "title": film["title"],
                "year": str(film["year"]),
                "format": "film",
                "description": film["synopsis"],
                "platforms": "",
            }
            for film in matches
        ],
        "justification": (
            "Mode démo : correspondance par mots-clés sur trois films. "
            "Avec OPENAI_API_KEY, les recommandations sont générées par un LLM."
        ),
        "mode": "demo",
    }
