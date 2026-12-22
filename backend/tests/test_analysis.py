"""Sentiment, résumé neutre et catalogue de démo."""
import pytest

from app import demo
from app.models import Review
from app.neutral_summary import NeutralSummaryGenerator
from app.sentiment import SentimentAnalyzer, sentiment_from_rating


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


def test_lexicon_analyzer_detects_polarity():
    analyzer = SentimentAnalyzer()
    assert analyzer.analyze_review(Review(content="Un film brillant et captivant."))["sentiment"] == "positif"
    assert analyzer.analyze_review(Review(content="Ennuyeux, confus et décevant."))["sentiment"] == "négatif"
    assert analyzer.analyze_review(Review(content="Rien à signaler."))["confidence"] == 0.0


def _review(content, sentiment):
    return Review(content=content, sentiment=sentiment)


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
    assert result["dominant_sentiment"] == "neutre"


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
