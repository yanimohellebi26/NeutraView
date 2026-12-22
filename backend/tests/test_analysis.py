"""Sentiment, résumé neutre et catalogue de démo."""
import pytest

from app import demo
from app.models import Review
from app.neutral_summary import NeutralSummaryGenerator
from app.sentiment import classify, sentiment_from_rating, sentiment_from_text


@pytest.mark.parametrize(
    ("rating", "scale", "expected"),
    [
        (9, 10, "positif"),
        (7, 10, "positif"),
        (6, 10, "neutre"),
        (5, 10, "neutre"),
        (4, 10, "négatif"),
        (4, 5, "positif"),
        (2, 5, "négatif"),
    ],
)
def test_sentiment_from_rating_thresholds(rating, scale, expected):
    assert sentiment_from_rating(rating, scale)["sentiment"] == expected


def test_sentiment_from_rating_confidence_grows_with_distance_to_midpoint():
    assert sentiment_from_rating(5, 10)["confidence"] == 0.0
    assert sentiment_from_rating(10, 10)["confidence"] == 100.0
    assert sentiment_from_rating(None) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Un film brillant et captivant.", "positif"),
        ("Ennuyeux, confus et décevant.", "négatif"),
        ("Superbe mais ennuyeux.", "neutre"),
        ("Pas réussi du tout.", "négatif"),
        ("Vu hier soir au cinéma.", None),
    ],
)
def test_sentiment_from_text(text, expected):
    assert sentiment_from_text(text) == expected


def test_classify_prefers_the_rating_then_the_text_then_nothing():
    assert classify(9, 10, "Ennuyeux.")["sentiment_source"] == "note"
    assert classify(9, 10, "Ennuyeux.")["sentiment"] == "positif"
    assert classify(None, 10, "Ennuyeux et raté.") == {
        "sentiment": "négatif", "confidence": 0.0, "sentiment_source": "lexique",
    }
    assert classify(None, 10, "Vu hier soir.")["sentiment"] == "indéterminé"


def _review(content, sentiment, source="note"):
    return Review(content=content, sentiment=sentiment, sentiment_source=source)


def test_undetermined_reviews_stay_out_of_the_distribution():
    reviews = [
        _review("Superbe.", "positif"),
        _review("Raté.", "négatif", "lexique"),
        _review("Vu hier.", "indéterminé", "aucune"),
        _review("Vu lundi.", "indéterminé", "aucune"),
    ]
    result = NeutralSummaryGenerator().generate_summary(reviews)
    assert result["sentiment_distribution"] == {"positif": 0.5, "négatif": 0.5, "neutre": 0.0}
    assert result["classified_count"] == 2
    assert result["sentiment_sources"] == {"note": 1, "lexique": 1, "aucune": 2}


def test_summary_when_no_review_can_be_classified():
    result = NeutralSummaryGenerator().generate_summary([_review("Vu hier.", "indéterminé", "aucune")])
    assert result["classified_count"] == 0
    assert result["dominant_sentiment"] == "indéterminé"
    assert "répartition impossible" in result["summary"]


def test_neutral_summary_counts_and_shared_points():
    reviews = [
        _review("La musique est superbe. Le scénario est original.", "positif"),
        _review("La musique porte le film. Le scénario manque de rythme.", "positif"),
        _review("Le scénario est confus mais la musique sauve tout.", "négatif"),
        _review("Correct, sans plus.", "neutre"),
    ]
    result = NeutralSummaryGenerator().generate_summary(reviews)
    assert result["sentiment_distribution"] == {"positif": 0.5, "négatif": 0.25, "neutre": 0.25}
    assert result["dominant_sentiment"] == "positif"
    assert result["summary"].startswith("Les avis sont partagés")
    # Mots partagés par plusieurs avis, sans mots-outils
    assert result["key_points"]["top_words"][:2] == ["musique", "scénario"]
    assert "est" not in result["key_points"]["top_words"]
    # L'éloge (musique) et la critique (scénario : « manque de rythme », « confus ») partagés
    points = [(p["aspect"], p["judgement"]) for p in result["key_points"]["shared_points"]]
    assert points == [("Musique", "favorable"), ("Scénario", "défavorable")]
    assert "- Musique : 2 avis pour, 0 contre" in result["summary"]
    assert "- Scénario : 1 avis pour, 2 contre" in result["summary"]


def test_neutral_summary_majority():
    reviews = [_review("Superbe.", "positif")] * 4 + [_review("Raté.", "négatif")]
    result = NeutralSummaryGenerator().generate_summary(reviews)
    assert result["summary"].startswith("Les avis sont majoritairement positifs (80 %)")


def test_neutral_summary_rounds_half_up_like_the_frontend():
    reviews = [_review("Superbe.", "positif")] * 5 + [_review("Raté.", "négatif")] * 2 + [_review("Bof.", "neutre")]
    result = NeutralSummaryGenerator().generate_summary(reviews)
    assert result["summary"].startswith("Les avis sont majoritairement positifs (63 %)")


def test_neutral_summary_without_reviews():
    result = NeutralSummaryGenerator().generate_summary([])
    assert result["summary"].startswith("Aucun avis")
    assert result["dominant_sentiment"] == "indéterminé"


@pytest.mark.parametrize(
    ("query", "film_id"),
    [
        ("Inception", "inception"),
        ("amélie poulain", "amelie"),
        ("LE FABULEUX DESTIN", "amelie"),
        ("기생충", "parasite"),
    ],
)
def test_find_film(query, film_id):
    assert demo.find_film(query)["id"] == film_id


@pytest.mark.parametrize("query", ["Titanic", "", "ab"])
def test_find_film_unknown(query):
    assert demo.find_film(query) is None


def test_demo_reviews_are_flagged_as_fictional():
    reviews = demo.reviews_for(demo.find_film("Inception"))
    assert reviews and all(r.source == demo.DEMO_SOURCE for r in reviews)
    assert all(r.rating is not None for r in reviews)
