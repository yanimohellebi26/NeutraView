"""Scraping IMDb / SensCritique : parsing hors ligne sur du HTML figé.

Le test réseau réel est désactivé par défaut (IMDb répond souvent par une page
anti-robot) : NEUTRAVIEW_LIVE_TESTS=1 pytest -m live pour l'exécuter.
"""
import asyncio
import os

import pytest

from app.models import Review
from app.scraper import (
    ReviewScraper,
    parse_imdb_reviews,
    parse_imdb_search,
    parse_senscritique_reviews,
)

IMDB_SEARCH_HTML = """
<ul>
  <li class="ipc-metadata-list-summary-item">
    <a class="ipc-metadata-list-summary-item__t" href="/title/tt0110912/?ref_=fn_al_tt_1">Pulp Fiction</a>
  </li>
</ul>
"""

IMDB_REVIEWS_HTML = """
<div class="lister-item-content">
  <a class="title">A masterpiece</a>
  <span class="display-name-link"><a>cinephile42</a></span>
  <span class="review-date">12 May 2020</span>
  <span class="rating-other-user-rating"><span>9</span><span>/10</span></span>
  <div class="text">Brilliant dialogue and great performances.</div>
</div>
<div class="lister-item-content">
  <a class="title">Overrated</a>
  <span class="display-name-link"><a>grumpy</a></span>
  <div class="text">Boring and far too long.</div>
  <span class="rating-other-user-rating"><span>3</span></span>
</div>
<div class="lister-item-content">
  <div class="text">No title, no rating.</div>
</div>
"""

SENSCRITIQUE_HTML = """
<div class="elco-review">
  <div class="elco-review-title">Culte</div>
  <div class="elco-review-content">Des dialogues brillants.</div>
  <div class="elco-review-author">Margot</div>
  <div class="elco-review-date">3 mars 2021</div>
  <div class="elrua-useraction-inner">8,5</div>
</div>
"""


def test_imdb_search_returns_reviews_url():
    assert parse_imdb_search(IMDB_SEARCH_HTML) == "https://www.imdb.com/title/tt0110912/reviews"


def test_imdb_search_without_result():
    assert parse_imdb_search("<html><body>Aucun résultat</body></html>") is None


def test_imdb_reviews_are_parsed_with_rating_based_sentiment():
    reviews = parse_imdb_reviews(IMDB_REVIEWS_HTML, "https://www.imdb.com/title/tt0110912/reviews")
    assert len(reviews) == 3
    first, second, third = reviews
    assert first.title == "A masterpiece"
    assert first.author == "cinephile42"
    assert first.rating == 9.0
    assert first.sentiment == "positif"
    assert first.source == "IMDb"
    assert second.sentiment == "négatif"
    assert third.title == "Avis sans titre"
    assert third.rating is None and third.sentiment == "indéterminé"


def test_unrated_review_with_a_clearly_negative_text_is_negative():
    html = '<div class="lister-item-content"><div class="text">Ennuyeux, confus et décevant.</div></div>'
    [review] = parse_imdb_reviews(html)
    assert review.rating is None
    assert (review.sentiment, review.sentiment_source) == ("négatif", "lexique")


def test_senscritique_reviews_accept_decimal_comma():
    [review] = parse_senscritique_reviews(SENSCRITIQUE_HTML)
    assert review.rating == 8.5
    assert review.author == "Margot"
    assert review.sentiment == "positif"
    assert review.source == "SensCritique"


class _Source:
    def __init__(self, result):
        self.result = result

    async def get_reviews(self, query):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_truncation_does_not_depend_on_confidence():
    extreme = [Review(title=f"extrême {i}", sentiment="positif", confidence=100.0) for i in range(10)]
    average = [Review(title=f"moyen {i}", sentiment="neutre", confidence=0.0) for i in range(10)]
    scraper = ReviewScraper()
    scraper.sources = {"IMDb": _Source(extreme), "SensCritique": _Source(average)}
    reviews = asyncio.run(scraper.search_reviews("Pulp Fiction", max_results=10))
    assert [r.title for r in reviews[:4]] == ["extrême 0", "moyen 0", "extrême 1", "moyen 1"]
    assert [r.sentiment for r in reviews].count("neutre") == 5


def test_search_ignores_failing_source_and_keeps_site_order():
    scraper = ReviewScraper()
    scraper.sources = {
        "IMDb": _Source(RuntimeError("IMDb HTTP 202")),
        "SensCritique": _Source([
            Review(title="tiède", confidence=10.0),
            Review(title="tranché", confidence=90.0),
        ]),
    }
    reviews = asyncio.run(scraper.search_reviews("Pulp Fiction", max_results=5))
    assert [r.title for r in reviews] == ["tiède", "tranché"]


@pytest.mark.live
@pytest.mark.skipif(os.getenv("NEUTRAVIEW_LIVE_TESTS") != "1", reason="test réseau désactivé")
def test_live_search_does_not_crash():
    reviews = asyncio.run(ReviewScraper().search_reviews("Pulp Fiction"))
    assert isinstance(reviews, list)
