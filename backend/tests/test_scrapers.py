"""Scraper Babelio : parsing hors ligne sur du HTML figé.

Le test réseau réel (Playwright + Chromium) est désactivé par défaut :
NEUTRAVIEW_LIVE_TESTS=1 pytest -m live pour l'exécuter.
"""
import asyncio
import os

import pytest

from app.scrapers import ReviewScraper, parse_babelio_reviews, parse_babelio_search

SEARCH_HTML = """
<div class="search_result">
  <a href="/livres/Hugo-Les-Miserables/2345">Les Misérables</a>
  <a href="/livres/Saint-Exupery-Le-Petit-Prince/36712">Le Petit Prince</a>
</div>
"""

REVIEWS_HTML = """
<div class="post_con">
  <div class="entete_critique">Une fable intemporelle 12 mars 2021</div>
  <div class="entete_login">lectrice_curieuse</div>
  <div class="entete_date">12 mars 2021</div>
  <div class="rateit" data-rating="5"></div>
  <div class="cri_corps_critique">
    Un conte poétique sur l'amitié, lu dans la maison de mon enfance.
    <span class="interaction">Signaler ce contenu</span>
  </div>
</div>
<div class="post_con">
  <div class="entete_critique">Pas pour moi</div>
  <span class="rateit-selected"></span>
  <div class="cri_corps_critique">Trop naïf à mon goût.</div>
</div>
"""


def test_search_returns_reviews_url_of_matching_title():
    url = parse_babelio_search(SEARCH_HTML, "Le Petit Prince")
    assert url == "https://www.babelio.com/livres/Saint-Exupery-Le-Petit-Prince/36712/critiques"


def test_search_without_match():
    assert parse_babelio_search(SEARCH_HTML, "Dune") is None


def test_reviews_are_parsed_on_a_five_point_scale():
    first, second = parse_babelio_reviews(REVIEWS_HTML, "https://www.babelio.com/x/critiques")
    assert first.title == "Une fable intemporelle"
    assert first.author == "lectrice_curieuse"
    assert first.rating == 5.0 and first.rating_scale == 5.0
    assert first.sentiment == "positif"
    assert "Signaler" not in first.content
    # Régression : « maison » contient « mai » et faisait disparaître tout le texte
    assert "maison de mon enfance" in first.content
    assert second.rating == 1.0
    assert second.sentiment == "négatif"
    assert second.author == "Anonyme"


def test_search_reviews_returns_empty_list_on_failure():
    class Failing:
        async def get_reviews(self, query):
            raise RuntimeError("navigateur absent")

    scraper = ReviewScraper()
    scraper.babelio_scraper = Failing()
    assert asyncio.run(scraper.search_reviews("Le Petit Prince")) == []


@pytest.mark.live
@pytest.mark.skipif(os.getenv("NEUTRAVIEW_LIVE_TESTS") != "1", reason="test réseau désactivé")
def test_live_babelio_does_not_crash():
    reviews = asyncio.run(ReviewScraper().search_reviews("Le Petit Prince"))
    assert isinstance(reviews, list)
