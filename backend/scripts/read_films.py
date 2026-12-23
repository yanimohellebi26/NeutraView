"""Relève les critiques de plusieurs films avec Gemini et Wikipédia (clé requise).

    cd backend
    python scripts/read_films.py eval      # dix films -> evaluation/critics.json (à relire ensuite)
    python scripts/read_films.py eval Dune # un film, affiché
    python scripts/read_films.py replace Dune # refait un film de l'évaluation
    python scripts/read_films.py record    # trois films de repli -> frontend/src/data/readings/

Un appel au modèle par film. Les textes cités viennent de Wikipédia (CC BY-SA 4.0).
"""
import asyncio
import json
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.main import _analyse, _story  # noqa: E402

EVALUATED = [
    "Titanic", "The Matrix", "Dune", "Intouchables", "La Haine", "Mad Max: Fury Road", "Joker", "Le Parrain",
    "Avatar", "Portrait de la jeune fille en feu",
]
RECORDED = {"inception": "Inception", "parasite": "Parasite", "amelie": "Le Fabuleux Destin d'Amélie Poulain"}


async def read(title: str, delay: float) -> dict:
    await asyncio.sleep(delay)
    start = time.monotonic()
    result = await _analyse(title, None, "en")
    film = result.get("film", {})
    print(f"{title} -> {film.get('article')} [{film.get('lang')}] {result['status']}, "
          f"{result.get('critics')} critiques, {len(result.get('marks', []))}/{result.get('extracted')} citations, "
          f"rejets {result.get('rejected')}, {time.monotonic() - start:.1f} s", flush=True)
    return result


async def read_all(titles: list) -> list:
    """Départs échelonnés : Wikipédia répond 429 aux rafales."""
    return await asyncio.gather(*(read(title, 5 * i) for i, title in enumerate(titles)))


async def record(slug: str, delay: float) -> None:
    result = await read(RECORDED[slug], delay)
    story = await _story(result["film"]["article"], result["film"]["lang"])
    out = BACKEND.parent / "frontend" / "src" / "data" / "readings"
    out.mkdir(parents=True, exist_ok=True)
    _write(out / f"{slug}.json", {**result, "story": story, "recorded": time.strftime("%Y-%m-%d")})


async def main(mode: str, names: list) -> None:
    if mode == "replace":  # relit quelques films et les remplace dans l'évaluation
        path = BACKEND / "evaluation" / "critics.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        fresh = {film["query"]: film for film in await read_all(names)}
        _write(path, {**data, "films": [fresh.get(film["query"], film) for film in data["films"]]})
    elif mode == "record":
        await asyncio.gather(*(record(slug, 5 * i) for i, slug in enumerate(names or RECORDED)))
    elif names:
        print(json.dumps(await read_all(names), ensure_ascii=False, indent=1))
    else:
        films = await read_all(EVALUATED)
        _write(BACKEND / "evaluation" / "critics.json", {"date": time.strftime("%Y-%m-%d"), "films": films})


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "eval", sys.argv[2:]))
