"""Configuration lue dans l'environnement (fichier .env à la racine du dépôt en local)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _get(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


# Gemini par Vertex AI. Sans clé, l'API garde la recherche de démo et le lexique.
VERTEX_API_KEY = _get("VERTEX_API_KEY")
VERTEX_PROJECT = _get("VERTEX_PROJECT")
VERTEX_LOCATION = _get("VERTEX_LOCATION", "global")
GEMINI_MODEL = _get("GEMINI_MODEL", "gemini-3.5-flash")

# Adresse ou URL jointe à l'en-tête User-Agent envoyé à Wikipédia (optionnel).
WIKIPEDIA_CONTACT = _get("WIKIPEDIA_CONTACT")

# Garde-fous : demandes par heure et par visiteur, par jour en tout, délai en secondes.
LIMIT_PER_HOUR = int(_get("LIMIT_PER_HOUR", "10"))
LIMIT_PER_DAY = int(_get("LIMIT_PER_DAY", "200"))
REQUEST_TIMEOUT = float(_get("REQUEST_TIMEOUT", "25"))

CORS_ORIGINS = [
    origin.strip()
    for origin in _get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173").split(",")
    if origin.strip()
]
