"""Scraper Babelio (avis de livres), expérimental et non branché sur l'API.

Nécessite Playwright + Chromium : `pip install -r requirements-scraping.txt`
puis `playwright install chromium`.

Les fonctions `parse_*` sont pures (HTML -> données) et testées hors ligne ;
seule la navigation dépend de Playwright.
"""
import asyncio
import logging
import re
from typing import List, Optional

from bs4 import BeautifulSoup

from .models import Review
from .sentiment import sentiment_from_rating

logger = logging.getLogger(__name__)

BASE_URL = "https://www.babelio.com"
MAX_REVIEWS = 10
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

SEARCH_SELECTORS = [
    "div.search_result a[href*='/livres/']",
    "div.livre a[href*='/livres/']",
    "div.resultat a[href*='/livres/']",
    "a[href*='/livres/']",
]
REVIEW_SELECTORS = [
    "div.post_con",
    "div.critique_con",
    "div.avis",
    "div.commentaire",
    "div.content div[class*='post']",
]
NOISE_CLASSES = {"rateit", "date", "entete", "interaction", "post_items"}
MONTHS = "janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre"
# « 12 mars 2021 » en fin de titre (et pas « maison », qui contient « mai »)
TRAILING_DATE = re.compile(rf"\s*\d{{1,2}}\s+({MONTHS})\s+\d{{4}}.*$", re.IGNORECASE)


def _first(element, selectors: List[str]):
    for selector in selectors:
        found = element.select_one(selector)
        if found:
            return found
    return None


def parse_babelio_search(html: str, query: str) -> Optional[str]:
    """URL de la page des critiques du premier livre dont le titre contient la requête."""
    soup = BeautifulSoup(html, "html.parser")
    wanted = query.lower()
    for selector in SEARCH_SELECTORS:
        for link in soup.select(selector):
            if wanted in link.get_text(strip=True).lower():
                return f"{BASE_URL}{link.get('href')}/critiques"
    return None


def _parse_rating(block) -> Optional[float]:
    widget = block.select_one(".rateit")
    if widget is not None and widget.get("data-rating"):
        try:
            return float(widget["data-rating"])
        except ValueError:
            return None
    stars = len(block.select(".rateit-selected"))
    return float(stars) if stars else None


def _parse_content(block) -> str:
    content = _first(block, [".cri_corps_critique", ".contenu", "div[class*='contenu']"])
    if content is None:
        return ""
    for element in content.find_all(["span", "div", "a"]):
        if NOISE_CLASSES & set(element.get("class") or []):
            element.decompose()
    text = content.get_text(" ", strip=True)
    for noise in ("Signaler ce contenu", "Page de la critique", "★"):
        text = text.replace(noise, "")
    return " ".join(text.split())


def parse_babelio_reviews(html: str, url: Optional[str] = None) -> List[Review]:
    soup = BeautifulSoup(html, "html.parser")
    blocks = []
    for selector in REVIEW_SELECTORS:
        blocks = soup.select(selector)
        if blocks:
            break

    reviews = []
    for block in blocks[:MAX_REVIEWS]:
        title_el = _first(block, [".entete_critique", ".titre_critique", "div[class*='titre']"])
        title = " ".join(title_el.get_text(" ", strip=True).replace("★", "").split()) if title_el else ""
        title = TRAILING_DATE.sub("", title).strip() or "Avis sans titre"
        author_el = _first(block, [".entete_login", ".username", "div[class*='user']"])
        date_el = _first(block, [".entete_date", ".date_avis", "div[class*='date']"])
        rating = _parse_rating(block)
        rated = sentiment_from_rating(rating, 5.0) or {"sentiment": "neutre", "confidence": 0.0}
        reviews.append(Review(
            title=title,
            content=_parse_content(block),
            author=author_el.get_text(strip=True) if author_el else "Anonyme",
            date=date_el.get_text(strip=True) if date_el else None,
            rating=rating,
            rating_scale=5.0,
            source="Babelio",
            url=url,
            sentiment=rated["sentiment"],
            confidence=rated["confidence"],
        ))
    return reviews


class BabelioScraper:
    BASE_URL = BASE_URL

    async def _wait_any(self, page, selectors: List[str], timeout: int) -> None:
        for selector in selectors:
            try:
                await page.wait_for_selector(selector, timeout=timeout)
                return
            except Exception:
                continue

    async def search_book_url(self, page, query: str) -> Optional[str]:
        logger.info("Recherche Babelio pour %r", query)
        await page.goto(BASE_URL, wait_until="domcontentloaded", timeout=60000)
        search_input = await page.wait_for_selector("input[type='text']", timeout=5000)
        if not search_input:
            logger.error("Champ de recherche Babelio introuvable")
            return None
        await search_input.fill(query)
        await search_input.press("Enter")
        await self._wait_any(page, SEARCH_SELECTORS, timeout=10000)
        return parse_babelio_search(await page.content(), query)

    async def get_reviews(self, query: str) -> List[Review]:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=USER_AGENT, locale="fr-FR")
            page = await context.new_page()
            try:
                url = await self.search_book_url(page, query)
                if not url:
                    logger.warning("Livre %r introuvable sur Babelio", query)
                    return []
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                await self._wait_any(page, REVIEW_SELECTORS, timeout=5000)
                return parse_babelio_reviews(await page.content(), url)
            finally:
                await context.close()
                await browser.close()


class ReviewScraper:
    def __init__(self):
        self.babelio_scraper = BabelioScraper()

    async def search_reviews(self, query: str, max_results: int = 10) -> List[Review]:
        """Recherche des avis sur Babelio ; renvoie une liste vide en cas d'échec."""
        try:
            reviews = await self.babelio_scraper.get_reviews(query)
        except Exception as exc:
            logger.error("Erreur lors de la recherche Babelio : %s", exc)
            return []
        reviews.sort(key=lambda r: r.confidence, reverse=True)
        return reviews[:max_results]


if __name__ == "__main__":  # essai manuel : python -m app.scrapers "Le Petit Prince"
    import sys

    logging.basicConfig(level=logging.INFO)
    found = asyncio.run(ReviewScraper().search_reviews(" ".join(sys.argv[1:]) or "Le Petit Prince"))
    for review in found:
        print(f"[{review.sentiment}] {review.title} ({review.rating}/5) — {review.content[:80]}")
