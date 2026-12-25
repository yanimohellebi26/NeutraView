"""API NeutraView : ce que disent les critiques d'un film, aspect par aspect, citations vérifiées."""
import asyncio
import logging
from dataclasses import replace
from typing import Awaitable, Dict, Literal, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from . import config, demo
from .critics import MAX_PASTED_CHARS, MAX_PASTED_REVIEWS, read_pasted, read_section, split_pasted
from .limits import DAY, RETRY_SOON, Cache, CallLimiter, LimitReached
from .llm import Gemini, LLMError
from .models import Language, PastedReviews, SuggestionRequest
from .story_summary import tell_story
from .suggestion import suggest
from .wikipedia import LICENSE, FilmPage, NotExact, Wikipedia, WikipediaError

logger = logging.getLogger("neutraview")

app = FastAPI(
    title="NeutraView API",
    description="Jugements de critiques nommés, classés par aspect, avec citations vérifiées mot pour mot.",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
)

llm = Gemini.from_config()
wikipedia = Wikipedia(config.WIKIPEDIA_CONTACT)
limiter = CallLimiter(config.LIMIT_PER_HOUR, config.LIMIT_PER_DAY)
queries = Cache()   # (langue, titre demandé) -> réponse complète
readings = Cache()  # (langue, article, révision) -> relevé
pages = Cache()     # (langue, article) -> page, pour l'histoire


def _count_call(request: Request) -> None:
    # Vercel et nginx écrivent X-Real-IP ; X-Forwarded-For peut être complété par le client.
    visitor = request.headers.get("x-real-ip") or (request.client.host if request.client else "inconnu")
    try:
        limiter.hit(visitor)
    except LimitReached as exc:
        raise HTTPException(429, str(exc), headers={"Retry-After": str(exc.retry_after)}) from exc


async def _within_deadline(work: Awaitable):
    try:
        return await asyncio.wait_for(work, config.REQUEST_TIMEOUT)
    except asyncio.TimeoutError as exc:
        raise HTTPException(504, "L'analyse a dépassé le délai prévu. Réessayez dans un instant.") from exc
    except (WikipediaError, LLMError) as exc:
        logger.warning("%s", exc)
        raise HTTPException(502, str(exc)) from exc


def _require_llm() -> None:
    if not llm.available:
        raise HTTPException(503, "Analyse en direct indisponible : aucune clé Gemini sur ce serveur.")


@app.get("/")
async def read_root() -> Dict:
    return {
        "name": "NeutraView",
        "live": llm.available,
        "model": llm.model if llm.available else None,
        "limits": {
            "per_hour": config.LIMIT_PER_HOUR, "reviews": MAX_PASTED_REVIEWS, "characters": MAX_PASTED_CHARS,
        },
    }


@app.get("/health")
async def health() -> Dict:
    return {"status": "ok", "live": llm.available}


def film_info(page: FilmPage) -> Dict:
    return {
        "title": page.name, "year": page.year, "article": page.title, "lang": page.lang,
        "url": page.url, "revision": page.revision, "revision_url": page.revision_url,
        "section": page.section_title, "license": LICENSE,
    }


async def _read(page: FilmPage) -> Dict:
    pages.put((page.lang, page.title), page)
    key = (page.lang, page.title, page.revision)
    reading = readings.get(key)
    if reading is None:
        reading = await read_section(llm, page.name, page.section)
        readings.put(key, reading, DAY if reading["enough"] else RETRY_SOON)
    return reading


async def _analyse(title: str, page_title: Optional[str], lang: str) -> Dict:
    if page_title:
        page = await wikipedia.open(lang, page_title)
        if page is None:
            raise HTTPException(404, f"« {page_title} » n'est pas un article de film.")
    else:
        page = await wikipedia.find(title)
    if isinstance(page, NotExact):
        return {"status": "not_found", "query": title, "alternatives": list(page.alternatives)}
    reading = await _read(page)
    if not reading["enough"]:
        # L'article de l'autre langue nomme parfois davantage de critiques.
        other = await wikipedia.translated(page)
        if other:
            second = await _read(other)
            if second["critics"] > reading["critics"]:
                page, reading = replace(other, alternatives=page.alternatives), second
    status = "ok" if reading["enough"] else "too_few"
    return {"status": status, "query": title, "film": film_info(page), "alternatives": list(page.alternatives), **reading}


def _lifetime(result: Dict) -> int:
    """Un relevé complet sert toute la journée ; un film introuvable ou trop peu documenté se retente vite."""
    return DAY if result["status"] == "ok" else RETRY_SOON


@app.get("/critics")
async def critics(
    request: Request, response: Response, title: str, page: Optional[str] = None, lang: Literal["en", "fr"] = "en",
) -> Dict:
    """Critiques cités par Wikipédia pour un film. `page` et `lang` : article choisi parmi les homonymes."""
    title = title.strip()
    if not title or len(title) > 120 or len(page or "") > 200:
        raise HTTPException(422, "Indiquez un titre de film (120 caractères au plus).")
    _require_llm()
    key = (lang, page) if page else ("", demo.normalize(title) or title)
    result = queries.get(key)
    if result is None:
        _count_call(request)
        result = await _within_deadline(_analyse(title, page, lang))
        queries.put(key, result, _lifetime(result))
    response.headers["Cache-Control"] = f"public, max-age=0, s-maxage={_lifetime(result)}"
    return result


@app.post("/paste")
async def paste(body: PastedReviews, request: Request) -> Dict:
    """Même relevé sur des avis collés. Rien n'est enregistré ni écrit dans les journaux."""
    if len(body.text) > MAX_PASTED_CHARS:
        raise HTTPException(422, f"Texte trop long : {MAX_PASTED_CHARS} caractères au plus.")
    reviews = split_pasted(body.text)
    if len(reviews) < 2:
        raise HTTPException(422, "Collez au moins deux avis, séparés par une ligne vide.")
    if len(reviews) > MAX_PASTED_REVIEWS:
        raise HTTPException(422, f"{len(reviews)} avis reçus, {MAX_PASTED_REVIEWS} au plus.")
    _count_call(request)
    reading = await _within_deadline(read_pasted(llm, reviews))
    status = "ok" if reading["enough"] else "too_few"
    return {"status": status, "title": body.title.strip(), "reviews": len(reviews), **reading}


async def _story(title: str, lang: str, language: Language) -> Dict:
    page = pages.get((lang, title)) or await wikipedia.open(lang, title)
    if page is None:
        raise HTTPException(404, f"« {title} » n'est pas un article de film.")
    return await tell_story(llm, page.name, page.lead, page.plot, language)


@app.get("/story")
async def story(
    request: Request, response: Response, page: str, lang: Literal["en", "fr"] = "en", language: Language = "fr",
) -> Dict:
    """Présentation sans spoiler d'après l'article ; sans clé, fiche des trois films de démo.

    `lang` : langue de l'article lu ; `language` : langue du texte rédigé.
    """
    if len(page) > 200:
        raise HTTPException(422, "Titre d'article trop long : 200 caractères au plus.")
    if not llm.available:
        film = demo.find_film(page)
        if film is None:
            _require_llm()
        return demo.story_from_catalog(film)
    key = ("story", lang, page, language)
    result = queries.get(key)
    if result is None:
        _count_call(request)
        result = await _within_deadline(_story(page, lang, language))
        queries.put(key, result)
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=86400"
    return result


@app.post("/suggestions")
async def suggestions(body: SuggestionRequest, request: Request) -> Dict:
    """Films proposés à partir d'une envie ; sans clé, mots-clés sur les trois films de démo."""
    wish = body.prompt.strip()
    if not wish:
        raise HTTPException(422, "Décrivez une envie en quelques mots.")
    if not llm.available:
        return demo.recommend_from_catalog(wish)
    _count_call(request)
    return await _within_deadline(suggest(llm, wish, body.language))
