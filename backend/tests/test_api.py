"""Parcours de l'API en mode démo (sans réseau ni clé)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_root_reports_demo_mode_without_llm(client):
    body = client.get("/").json()
    assert body["mode"] == "demo"
    assert body["llm"] is False


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_films_lists_demo_catalog(client):
    titles = {film["title"] for film in client.get("/films").json()["films"]}
    assert {"Inception", "Parasite"} <= titles


def test_search_returns_reviews_distribution_and_summary(client):
    response = client.get("/search/Inception")
    assert response.status_code == 200
    body = response.json()
    assert body["film"]["director"] == "Christopher Nolan"
    assert body["total"] == len(body["reviews"]) > 0
    assert body["notice"] and "FICTIFS" in body["notice"]
    distribution = body["neutral_summary"]["sentiment_distribution"]
    assert set(distribution) == {"positif", "négatif", "neutre"}
    assert sum(distribution.values()) == pytest.approx(1.0, abs=0.01)
    assert body["neutral_summary"]["summary"].startswith("Les avis sont")
    # Une seule répartition dans toute la réponse
    assert response.text.count('"sentiment_distribution"') == 1
    assert body["neutral_summary"]["classified_count"] == body["total"]
    assert body["abstractive_summary"] is None


def test_search_is_accent_and_case_insensitive(client):
    body = client.get("/search/AMELIE").json()
    assert body["film"]["id"] == "amelie"


def test_search_respects_max_results(client):
    assert client.get("/search/Parasite", params={"max_results": 3}).json()["total"] == 3


def test_search_unknown_title_is_404_with_available_titles(client):
    response = client.get("/search/Titanic")
    assert response.status_code == 404
    assert "Inception" in response.json()["detail"]


def test_story_without_key_falls_back_to_demo_sheet(client):
    body = client.get("/story/Parasite").json()
    assert body["mode"] == "demo"
    assert "Kim" in body["general_summary"]
    assert "Bong Joon-ho" in body["additional_info"]


def test_story_without_key_and_unknown_title_is_503(client):
    assert client.get("/story/Titanic").status_code == 503


def test_suggestions_without_key_use_demo_keywords(client):
    body = client.post("/suggestions", json={"prompt": "un film sur les rêves et la réalité"}).json()
    assert body["mode"] == "demo"
    assert body["recommendations"][0]["title"] == "Inception"


def test_suggestions_reject_empty_prompt(client):
    assert client.post("/suggestions", json={"prompt": "  "}).status_code == 422


def test_user_profiles_unavailable_in_demo_mode(client):
    assert client.get("/user/quelquun").status_code == 404
