"""Exporte les réponses de l'API (mode démo, sans clé) pour la démo statique du frontend.

    cd backend && python scripts/export_static_demo.py

Écrit frontend/public/demo-api/ (réponses rejouées par `npm run build:static`) et
frontend/src/api/static-parity.json (cas de test : le portage JavaScript de la
recherche de titre et des suggestions doit donner les mêmes résultats que Python).
La CI vérifie que ces fichiers sont à jour.
"""
import json
import os
import sys
from pathlib import Path

os.environ["NEUTRAVIEW_MODE"] = "demo"
os.environ["OPENAI_API_KEY"] = ""
os.environ["NEUTRAVIEW_USE_T5"] = "0"

BACKEND = Path(__file__).resolve().parents[1]
FRONTEND = BACKEND.parent / "frontend"
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient  # noqa: E402

from app import demo  # noqa: E402
from app.main import app  # noqa: E402

OUT = FRONTEND / "public" / "demo-api"
PARITY = FRONTEND / "src" / "api" / "static-parity.json"

TITLE_QUERIES = [
    "Inception", "inception", "AMELIE", "Amélie Poulain", "le fabuleux destin",
    "Parasite", "기생충", "gisaengchung", "Titanic", "ab", "", "rêve",
]
PROMPTS = [
    "un thriller sur les rêves et la réalité",
    "une satire sociale sur les inégalités",
    "une comédie romantique à Paris",
    "un western spaghetti",
]


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def main() -> None:
    client = TestClient(app)

    def get(path: str):
        response = client.get(path)
        response.raise_for_status()
        return response.json()

    status = get("/")
    status["static"] = True
    write(OUT / "status.json", status)
    write(OUT / "films.json", get("/films"))
    write(OUT / "catalog.json", demo.catalog())
    for film in demo.list_films():
        write(OUT / "search" / f"{film['id']}.json", get(f"/search/{film['id']}"))
        write(OUT / "story" / f"{film['id']}.json", get(f"/story/{film['id']}"))

    parity = {
        "find_film": {query: (demo.find_film(query) or {}).get("id") for query in TITLE_QUERIES},
        "recommend": {
            prompt: [rec["title"] for rec in demo.recommend_from_catalog(prompt)["recommendations"]]
            for prompt in PROMPTS
        },
    }
    write(PARITY, parity)
    print(f"Export écrit dans {OUT.relative_to(BACKEND.parent)} et {PARITY.relative_to(BACKEND.parent)}")


if __name__ == "__main__":
    main()
