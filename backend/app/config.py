"""Configuration lue dans l'environnement (fichier backend/.env en local)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _flag(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


# "demo" : avis d'exemple embarqués, aucun accès réseau ni clé requise.
# "live" : scraping IMDb / SensCritique en direct (fragile, voir README).
MODE = os.getenv("NEUTRAVIEW_MODE", "demo").strip().lower()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or None
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Résumé abstractif T5 (nécessite requirements-ml.txt : torch + transformers).
USE_T5 = _flag("NEUTRAVIEW_USE_T5")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173",
    ).split(",")
    if origin.strip()
]
