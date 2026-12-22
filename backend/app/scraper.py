"""Scraping des avis IMDb et SensCritique (mode « live »).

Limites connues (vérifiées en décembre 2026) :
- IMDb répond 202 avec une page de challenge anti-robot aux requêtes HTTP
  simples : la recherche échoue et la source est ignorée.
- SensCritique est une application Next.js : la navigation passe par Playwright
  (`pip install -r requirements-scraping.txt && playwright install chromium`),
  et les sélecteurs `.elco-*` ci-dessous viennent de l'ancien balisage, absent du
  HTML actuel. Sans Playwright, ou sans résultat, la source est ignorée.
- Les sélecteurs CSS dépendent du balisage des sites et cassent quand il change.

Les fonctions `parse_*` sont pures (HTML -> données) et testées hors ligne.
"""
import asyncio
import logging
import re
from datetime import datetime
from itertools import zip_longest
from typing import Dict, List, Optional
from urllib.parse import quote_plus

import aiohttp
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_fixed

from .models import Review, UserProfile
from .sentiment import UNDETERMINED, classify

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

IMDB_BASE = "https://www.imdb.com"
SENSCRITIQUE_BASE = "https://www.senscritique.com"
MAX_REVIEWS_PER_SOURCE = 10


def _text(element, default: str) -> str:
    return element.get_text(strip=True) if element else default


def _float(element) -> Optional[float]:
    if not element:
        return None
    try:
        return float(element.get_text(strip=True).replace(",", "."))
    except ValueError:
        return None


def _review(title, content, author, date, rating, source, url=None, scale=10.0) -> Review:
    return Review(
        title=title,
        content=content,
        author=author,
        date=date,
        rating=rating,
        rating_scale=scale,
        source=source,
        url=url,
        **classify(rating, scale, content),
    )


# --- IMDb --------------------------------------------------------------------

def parse_imdb_search(html: str) -> Optional[str]:
    """Renvoie l'URL de la page des avis du premier titre trouvé."""
    soup = BeautifulSoup(html, "html.parser")
    first_result = (
        soup.select_one(".result_text a")
        or soup.select_one(".ipc-metadata-list-summary-item__t")
        or soup.select_one(".ipc-metadata-list-summary-item__tc a")
    )
    if not first_result:
        return None
    match = re.search(r"/title/tt\d+/", first_result.get("href", ""))
    return f"{IMDB_BASE}{match.group(0)}reviews" if match else None


def parse_imdb_reviews(html: str, url: Optional[str] = None) -> List[Review]:
    soup = BeautifulSoup(html, "html.parser")
    reviews = []
    for block in soup.select(".lister-item-content")[:MAX_REVIEWS_PER_SOURCE]:
        reviews.append(_review(
            title=_text(block.select_one(".title") or block.select_one(".review-title"), "Avis sans titre"),
            content=_text(block.select_one(".text") or block.select_one(".content .text"), ""),
            author=_text(block.select_one(".display-name-link") or block.select_one(".author"), "Anonyme"),
            date=_text(block.select_one(".review-date") or block.select_one(".date"), None),
            rating=_float(block.select_one(".rating-other-user-rating span")),
            source="IMDb",
            url=url,
        ))
    return reviews


class IMDbScraper:
    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1), reraise=True)
    async def fetch(self, session: aiohttp.ClientSession, url: str) -> str:
        async with session.get(url, headers=HEADERS) as resp:
            # 202 = page de challenge anti-robot (AWS WAF), pas un vrai contenu
            if resp.status != 200:
                raise RuntimeError(f"IMDb HTTP {resp.status} pour {url}")
            return await resp.text()

    async def get_reviews(self, query: str) -> List[Review]:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            html = await self.fetch(session, f"{IMDB_BASE}/find/?q={quote_plus(query)}&s=tt")
            reviews_url = parse_imdb_search(html)
            if not reviews_url:
                logger.warning("Aucun résultat IMDb pour %r", query)
                return []
            return parse_imdb_reviews(await self.fetch(session, reviews_url), reviews_url)


# --- SensCritique -------------------------------------------------------------

def parse_senscritique_reviews(html: str, url: Optional[str] = None) -> List[Review]:
    soup = BeautifulSoup(html, "html.parser")
    reviews = []
    for el in soup.select(".elco-review")[:MAX_REVIEWS_PER_SOURCE]:
        reviews.append(_review(
            title=_text(el.select_one(".elco-review-title"), "Avis sans titre"),
            content=_text(el.select_one(".elco-review-content"), ""),
            author=_text(el.select_one(".elco-review-author"), "Anonyme"),
            date=_text(el.select_one(".elco-review-date"), None),
            rating=_float(el.select_one(".elrua-useraction-inner")),
            source="SensCritique",
            url=url,
        ))
    return reviews


class SensCritiqueScraper:
    async def get_reviews(self, query: str) -> List[Review]:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.warning("Playwright absent : source SensCritique ignorée "
                           "(pip install -r requirements-scraping.txt)")
            return []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                await page.goto(f"{SENSCRITIQUE_BASE}/search?query={quote_plus(query)}", timeout=30000)
                await page.wait_for_selector(".elco-product-title a", timeout=5000)
                link = await page.query_selector(".elco-product-title a")
                if not link:
                    logger.warning("Aucun résultat SensCritique pour %r", query)
                    return []
                url = f"{SENSCRITIQUE_BASE}{await link.get_attribute('href')}/critiques"
                await page.goto(url, timeout=30000)
                await page.wait_for_selector(".elco-review", timeout=5000)
                return parse_senscritique_reviews(await page.content(), url)
            finally:
                await browser.close()


# --- Agrégation ---------------------------------------------------------------

class ReviewScraper:
    def __init__(self):
        self.sources = {"IMDb": IMDbScraper(), "SensCritique": SensCritiqueScraper()}
        self.user_profiles: Dict[str, UserProfile] = {}

    async def search_reviews(self, query: str, max_results: int = 10) -> List[Review]:
        """Interroge toutes les sources en parallèle ; une source en échec est ignorée.

        Les avis gardent l'ordre de leur site et les sources alternent : la limite
        `max_results` n'écarte ni un sentiment ni une source en particulier.
        """
        names = list(self.sources)
        results = await asyncio.gather(
            *(self.sources[name].get_reviews(query) for name in names),
            return_exceptions=True,
        )
        by_source: List[List[Review]] = []
        for name, result in zip(names, results, strict=False):
            if isinstance(result, Exception):
                logger.warning("Source %s en échec : %s", name, result)
                continue
            by_source.append(result)
        alternated = [review for rank in zip_longest(*by_source) for review in rank if review is not None]
        return alternated[:max_results]

    async def get_user_profile_imdb(self, username: str) -> Optional[UserProfile]:
        """Profil d'un utilisateur IMDb à partir de sa page d'avis."""
        if username in self.user_profiles:
            return self.user_profiles[username]
        url = f"{IMDB_BASE}/user/{username}/reviews"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            async with session.get(url, headers=HEADERS) as response:
                if response.status != 200:
                    logger.warning("IMDb HTTP %s pour %s", response.status, url)
                    return None
                html = await response.text()
        reviews = [r.model_copy(update={"author": username}) for r in parse_imdb_reviews(html, url)]
        return self._store_profile(username, "IMDb", reviews)

    async def get_user_profile_senscritique(self, username: str) -> Optional[UserProfile]:
        """Profil d'un utilisateur SensCritique à partir de sa collection."""
        if username in self.user_profiles:
            return self.user_profiles[username]
        url = f"{SENSCRITIQUE_BASE}/{username}/collection"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            async with session.get(url, headers=HEADERS) as response:
                if response.status != 200:
                    logger.warning("SensCritique HTTP %s pour %s", response.status, url)
                    return None
                html = await response.text()
        soup = BeautifulSoup(html, "html.parser")
        reviews = [
            _review(
                title=_text(el.select_one(".elco-title a"), "Avis sans titre"),
                content="",
                author=username,
                date=datetime.now().date().isoformat(),
                rating=_float(el.select_one(".elrua-useraction-inner")),
                source="SensCritique",
                url=url,
            )
            for el in soup.select(".elco-collection-item")
        ]
        return self._store_profile(username, "SensCritique", reviews)

    def _store_profile(self, username: str, source: str, reviews: List[Review]) -> UserProfile:
        total = len(reviews)
        ratings = [r.rating for r in reviews if r.rating is not None]
        counts = {"positif": 0, "neutre": 0, "négatif": 0, UNDETERMINED: 0}
        for review in reviews:
            counts[review.sentiment] += 1
        profile = UserProfile(
            username=username,
            source=source,
            total_reviews=total,
            average_rating=sum(ratings) / len(ratings) if ratings else 0.0,
            sentiment_distribution=counts,
            favorite_genres=[],
            review_history=reviews,
            personality_traits={
                "critique": counts["négatif"] / total if total else 0,
                "enthousiaste": counts["positif"] / total if total else 0,
                "neutre": counts["neutre"] / total if total else 0,
            },
        )
        self.user_profiles[username] = profile
        return profile
