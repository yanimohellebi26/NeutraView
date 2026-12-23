"""Recherche du film et choix de la section critique, sur des réponses simulées."""
import asyncio
import io
import urllib.error
from urllib.parse import parse_qs, urlparse

import pytest

from app.wikipedia import NotExact, Wikipedia, WikipediaError, pick_critics_section, rank_candidates, split_sections

LONG = "Peter Travers of Rolling Stone praised the film. " * 40

ARTICLE = f"""Dune is a 2021 epic space opera film directed by Denis Villeneuve.

== Plot ==
A duke moves to a desert planet.

== Reception ==

=== Box office ===
It earned money.

=== Critical response ===
{LONG}

==== Retrospective ====
Still liked.

=== Accolades ===
Many prizes.
"""


class FakeWiki:
    """`articles` : {(langue, titre): (extrait, titre dans l'autre langue)}."""

    def __init__(self, articles, search=None, prefix=None, redirects=None):
        self.articles, self.search, self.prefix = articles, search or {}, prefix or {}
        self.redirects, self.urls = redirects or {}, []

    def __call__(self, url, headers):
        self.urls.append(url)
        lang = urlparse(url).netloc.split(".")[0]
        query = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if "list" in query:
            return {"query": {"search": [{"title": t} for t in self.search.get(lang, [])],
                              "prefixsearch": [{"title": t} for t in self.prefix.get(lang, [])]}}
        title = self.redirects.get(query["titles"], query["titles"])
        if (lang, title) not in self.articles:
            return {"query": {"pages": [{"title": title, "missing": True}]}}
        extract, link = self.articles[(lang, title)]
        return {"query": {"pages": [{
            "title": title, "extract": extract, "lastrevid": 42, "fullurl": f"https://{lang}.wikipedia.org/wiki/x",
            "langlinks": [{"title": link}] if link else [],
        }]}}


def find(fake, title):
    return asyncio.run(Wikipedia(opener=fake).find(title))


def test_the_critics_section_excludes_box_office_and_prizes():
    title, text = pick_critics_section(split_sections(ARTICLE)[1])
    assert title == "Critical response"
    assert "Travers" in text and "Still liked" in text
    assert "earned" not in text and "prizes" not in text


def test_general_reception_section_skips_its_other_subsections():
    _, sections = split_sections("A film.\n== Reception ==\nLiked by A.\n=== Box office ===\nMoney.\n=== Reviews by country ===\nB.")
    assert pick_critics_section(sections) == ("Reception", "Liked by A.\nB.")


def test_namesakes_are_offered():
    fake = FakeWiki(
        {("en", "Dune (2021 film)"): (ARTICLE, None)},
        search={"en": ["Dune (2021 film)", "Dune: Part Two", "Dune (novel)"]},
        prefix={"en": ["Dune (novel)", "Dune (1984 film)", "Dune (franchise)", "Dune (film, 2021)"]},
    )
    page = find(fake, "dune")
    assert (page.name, page.year, page.revision) == ("Dune", 2021, 42)
    assert page.revision_url == "https://en.wikipedia.org/w/index.php?oldid=42"
    assert page.alternatives == ({"title": "Dune (1984 film)", "lang": "en"},)
    assert not any("fr.wikipedia" in url for url in fake.urls)


def test_an_article_that_is_not_a_film_is_skipped():
    fake = FakeWiki(
        {("en", "Titanic"): ("RMS Titanic was a British ocean liner.", None),
         ("en", "Titanic (1997 film)"): (ARTICLE, None)},
        search={"en": ["Titanic (1997 film)", "Titanic"]},
    )
    assert find(fake, "Titanic").title == "Titanic (1997 film)"


def test_french_title_falls_back_to_french_then_keeps_the_longest_section():
    french = "Le Parrain est un film américain sorti en 1972.\n== Accueil critique ==\nCourt."
    fake = FakeWiki(
        {("fr", "Le Parrain (film)"): (french, "The Godfather"), ("en", "The Godfather"): (ARTICLE, None)},
        search={"fr": ["Le Parrain (film)"]},
    )
    assert find(fake, "Le Parrain").title == "The Godfather"


def test_redirect_is_followed():
    fake = FakeWiki({("en", "The Intouchables"): (ARTICLE, None)}, redirects={"Intouchables": "The Intouchables"})
    assert find(fake, "Intouchables").title == "The Intouchables"


def test_unknown_title_proposes_near_films_without_choosing():
    fake = FakeWiki({}, search={"en": ["The Godfather", "The Godfather (film series)", "List of films"]})
    assert find(fake, "Godfahter") == NotExact(({"title": "The Godfather", "lang": "en"},))


@pytest.mark.parametrize(("typed", "article"), [
    ("Dune 1984", "Dune (1984 film)"), ("DUNE", "Dune (film, 2021)"), ("amelie", "Amélie"),
])
def test_exact_titles(typed, article):
    assert rank_candidates(typed, [article], [])[0] == [article]


@pytest.mark.parametrize(("delay", "expected_calls"), [("0", 2), ("60", 1)])
def test_429_is_retried_once_after_the_requested_delay(delay, expected_calls):
    calls = []

    def refuse(url, headers):
        calls.append(headers["User-Agent"])
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {"Retry-After": delay}, io.BytesIO())

    with pytest.raises(WikipediaError, match="429"):
        asyncio.run(Wikipedia(opener=refuse).find("Dune"))
    assert len(calls) == expected_calls and "@" not in calls[0]
