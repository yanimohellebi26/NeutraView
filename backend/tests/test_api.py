"""Routes : mode direct simulé, garde-fous, repli sans clé."""
import asyncio
import json
import runpy
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.critics import OVERALL
from app.limits import Cache, CallLimiter, LimitReached
from app.llm import Gemini, LLMError
from app.shared_points import FAVORABLE
from app.wikipedia import FilmPage, NotExact, WikipediaError

SECTION = "Ann Lee of Empire praised the film. Bob Ray praised the film. Cid Fox praised the film."
PAGE = FilmPage("Dune (2021 film)", "en", "https://en.wikipedia.org/wiki/Dune", 7, "A 2021 film.", "Critical response",
                SECTION, "A duke.", ({"title": "Dune (1984 film)", "lang": "en"},))


class FakeLLM:
    available, model = True, "modele-test"

    def __init__(self):
        self.calls = 0
        self.answer = {"marks": [
            {"critic": name, "outlet": "", "quote": "praised the film", "aspect": OVERALL, "judgement": FAVORABLE}
            for name in ("Ann Lee", "Bob Ray", "Cid Fox")
        ]}

    async def json(self, system, data, schema, max_tokens=0):
        self.calls += 1
        self.system = system
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class FakeWikipedia:
    def __init__(self, result=PAGE):
        self.result, self.opened, self.translation = result, [], None

    async def find(self, title):
        if isinstance(self.result, Exception):
            raise self.result
        if self.result == "lent":
            await asyncio.sleep(5)
        return self.result

    async def translated(self, page):
        return self.translation

    async def open(self, lang, title):
        self.opened.append((lang, title))
        return self.result


@pytest.fixture
def live(monkeypatch):
    fakes = {"llm": FakeLLM(), "wikipedia": FakeWikipedia(), "limiter": CallLimiter(10, 200),
             "queries": Cache(), "readings": Cache(), "pages": Cache()}
    for name, value in fakes.items():
        monkeypatch.setattr(main, name, value)
    return fakes


@pytest.fixture
def client():
    return TestClient(main.app)


def test_status_without_key(client):
    body = client.get("/").json()
    assert body["live"] is False and body["model"] is None
    assert client.get("/health").json()["status"] == "ok"


def test_critics_answer(live, client):
    response = client.get("/critics", params={"title": "Dune"})
    body = response.json()
    assert body["status"] == "ok" and body["critics"] == 3
    assert body["film"] == {
        "title": "Dune", "year": 2021, "article": "Dune (2021 film)", "lang": "en",
        "url": "https://en.wikipedia.org/wiki/Dune", "revision": 7,
        "revision_url": "https://en.wikipedia.org/w/index.php?oldid=7", "section": "Critical response",
        "license": "CC BY-SA 4.0",
    }
    assert "s-maxage" in response.headers["cache-control"]
    assert "%" not in json.dumps(body["summary"])


def test_same_title_and_same_revision_use_the_cache(live, client):
    client.get("/critics", params={"title": "Dune"})
    client.get("/critics", params={"title": " DUNE "})
    client.get("/critics", params={"title": "Dune", "page": "Dune (2021 film)"})
    assert live["llm"].calls == 1
    assert live["wikipedia"].opened == [("en", "Dune (2021 film)")]


def test_too_few_critics(live, client):
    live["llm"].answer = {"marks": []}
    assert client.get("/critics", params={"title": "Dune"}).json()["status"] == "too_few"


def test_an_incomplete_reading_is_not_kept_all_day(live, client):
    now = [0.0]
    for name in ("queries", "readings", "pages"):
        setattr(main, name, Cache(clock=lambda: now[0]))
    complete, live["llm"].answer = live["llm"].answer, {"marks": []}
    first = client.get("/critics", params={"title": "Dune"})
    assert first.json()["status"] == "too_few" and "s-maxage=600" in first.headers["cache-control"]
    live["llm"].answer = complete
    now[0] = 601
    second = client.get("/critics", params={"title": "Dune"})
    assert second.json()["status"] == "ok" and "s-maxage=86400" in second.headers["cache-control"]
    now[0] = 80000
    client.get("/critics", params={"title": "Dune"})
    assert live["llm"].calls == 2


def test_the_other_language_is_read_when_it_names_more_critics(live, client):
    live["wikipedia"].result = replace(PAGE, section="Ann Lee praised the film.")
    live["wikipedia"].translation = replace(PAGE, title="Dune (film, 2021)", lang="fr")
    body = client.get("/critics", params={"title": "Dune"}).json()
    assert body["status"] == "ok" and body["film"]["lang"] == "fr" and body["alternatives"]
    assert live["llm"].calls == 2


def test_unknown_title_lists_near_films_without_calling_the_model(live, client):
    live["wikipedia"].result = NotExact(({"title": "The Godfather", "lang": "en"},))
    body = client.get("/critics", params={"title": "Godfahter"}).json()
    assert body["status"] == "not_found" and body["alternatives"][0]["title"] == "The Godfather"
    assert live["llm"].calls == 0


def test_quota_gives_429_with_a_delay_but_cached_films_stay_open(live, client):
    for i in range(10):
        assert client.get("/critics", params={"title": f"film {i}"}).status_code == 200
    refused = client.get("/critics", params={"title": "un de trop"})
    assert refused.status_code == 429 and int(refused.headers["retry-after"]) > 0
    assert "cache-control" not in refused.headers
    assert client.get("/critics", params={"title": "film 3"}).status_code == 200
    assert client.get("/critics", params={"title": "x"}, headers={"X-Forwarded-For": "1.2.3.4"}).status_code == 429
    assert client.get("/critics", params={"title": "x"}, headers={"X-Real-IP": "1.2.3.4"}).status_code == 200


@pytest.mark.parametrize("failing", ["llm", "wikipedia"])
def test_failures_give_502(live, client, failing):
    if failing == "llm":
        live["llm"].answer = LLMError("Gemini a répondu HTTP 500.")
    else:
        live["wikipedia"].result = WikipediaError("Wikipédia a répondu HTTP 503.")
    assert client.get("/critics", params={"title": "Dune"}).status_code == 502


def test_deadline_gives_504(live, client, monkeypatch):
    monkeypatch.setattr(config, "REQUEST_TIMEOUT", 0.05)
    live["wikipedia"].result = "lent"
    assert client.get("/critics", params={"title": "Dune"}).status_code == 504


def test_critics_without_key_is_503(client):
    assert client.get("/critics", params={"title": "Dune"}).status_code == 503


@pytest.mark.parametrize("title", ["", "   ", "x" * 121])
def test_bad_titles(live, client, title):
    assert client.get("/critics", params={"title": title}).status_code == 422


@pytest.mark.parametrize(("text", "message"), [
    ("Un seul avis.", "au moins deux"),
    ("\n\n".join(["Bon film."] * 21), "20 au plus"),
    ("a b " * 4000, "15000"),
])
def test_paste_limits(live, client, text, message):
    response = client.post("/paste", json={"text": text})
    assert response.status_code == 422 and message in response.json()["detail"]
    assert live["llm"].calls == 0


def test_paste_works_without_key(client):
    text = "La musique est superbe.\n\nUne musique magnifique.\n\nLa fin est décevante."
    body = client.post("/paste", json={"text": text}).json()
    assert body["status"] == "ok" and body["method"] == "lexique" and body["reviews"] == 3
    assert body["rows"][0]["aspect"] == "Musique"


def test_story_and_suggestions_without_key_use_the_catalogue(client):
    story = client.get("/story", params={"page": "Parasite", "lang": "fr"}).json()
    assert story["mode"] == "demo" and "Kim" in story["general_summary"]
    assert client.get("/story", params={"page": "Titanic"}).status_code == 503
    films = client.post("/suggestions", json={"prompt": "un film sur les rêves et la réalité"}).json()
    assert films["mode"] == "demo" and films["recommendations"][0]["title"] == "Inception"
    assert client.post("/suggestions", json={"prompt": "  "}).status_code == 422


def test_story_and_suggestions_with_the_model(live, client):
    live["llm"].answer = {"general_summary": "Un duc.", "character_analysis": "Paul.", "additional_info": 3}
    story = client.get("/story", params={"page": "Dune (2021 film)"}).json()
    assert story["mode"] == "llm" and story["additional_info"] == "3"
    live["llm"].answer = {"analysis": "Mémoire.", "recommendations": [{"title": "Memento", "year": 2000}, {"year": 1}, "x"]}
    films = client.post("/suggestions", json={"prompt": "la mémoire"}).json()
    assert films["recommendations"] == [{"title": "Memento", "year": "2000", "description": ""}]


def test_the_english_page_gets_english_texts(live, client):
    live["llm"].answer = {"general_summary": "Un duc."}
    client.get("/story", params={"page": "Dune (2021 film)"})
    assert "en anglais" not in live["llm"].system
    live["llm"].answer = {"general_summary": "A duke."}
    story = client.get("/story", params={"page": "Dune (2021 film)", "language": "en"}).json()
    assert story["general_summary"] == "A duke." and "en anglais" in live["llm"].system
    client.post("/suggestions", json={"prompt": "memory", "language": "en"})
    assert "en anglais" in live["llm"].system
    assert client.get("/story", params={"page": "Dune", "language": "de"}).status_code == 422


def test_limiter_windows():
    now = [0.0]
    limiter = CallLimiter(per_hour=1, per_day=2, clock=lambda: now[0])
    limiter.hit("a")
    with pytest.raises(LimitReached, match="une heure"):
        limiter.hit("a")
    limiter.hit("b")
    with pytest.raises(LimitReached, match="journée"):
        limiter.hit("c")
    now[0] = 86401
    limiter.hit("a")


def _gemini(handler):
    return Gemini("cle-secrete", "projet", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def test_gemini_request_keeps_data_apart_from_instructions():
    seen = {}

    def handler(request):
        seen.update(url=str(request.url), key=request.headers["x-goog-api-key"], body=json.loads(request.content))
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "{\"marks\": []}"}]}}]})

    assert asyncio.run(_gemini(handler).json("consignes", "données", {"type": "OBJECT"})) == {"marks": []}
    assert "cle-secrete" not in seen["url"] and seen["key"] == "cle-secrete"
    assert "données" not in json.dumps(seen["body"]["systemInstruction"], ensure_ascii=False)
    assert seen["body"]["generationConfig"]["responseMimeType"] == "application/json"


@pytest.mark.parametrize("response", [
    httpx.Response(500), httpx.Response(200, json={}),
    httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "pas du JSON"}]}}]}),
    httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "[]"}]}}]}),
])
def test_gemini_failures_are_errors_without_the_key(response):
    with pytest.raises(LLMError) as error:
        asyncio.run(_gemini(lambda request: response).json("c", "d", {}))
    assert "cle-secrete" not in str(error.value)


def test_vercel_entry_serves_the_api_under_its_prefix():
    entry = runpy.run_path(str(Path(__file__).resolve().parents[2] / "api" / "index.py"))
    client = TestClient(entry["app"])
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/health").status_code == 404


def test_vercel_runs_the_versions_tested_here():
    root = Path(__file__).resolve().parents[2]

    def pins(name):
        lines = (line.split("#")[0].strip() for line in (root / name).read_text(encoding="utf-8").splitlines())
        return {line for line in lines if line}
    vercel = pins("api/requirements.txt")
    assert vercel and all("==" in pin for pin in vercel)
    assert vercel <= pins("backend/requirements.txt")
