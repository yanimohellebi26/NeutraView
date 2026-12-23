"""Points partagés : regroupement par aspect et par jugement, soutien d'au moins deux avis."""
import sys
from pathlib import Path

import pytest

from app import demo
from app.models import Review
from app.shared_points import FAVORABLE, UNFAVORABLE, find_shared_points, judge_sentence

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from evaluate_critics import evaluate as evaluate_critics  # noqa: E402
from evaluate_points import evaluate  # noqa: E402


def _reviews(*contents):
    return [Review(author=f"auteur {i}", title="", content=content) for i, content in enumerate(contents)]


def _summary(points):
    return [(p["aspect"], p["judgement"], p["favorable_count"], p["unfavorable_count"]) for p in points]


@pytest.mark.parametrize("film_id", ["inception", "parasite", "amelie"])
def test_every_displayed_point_has_two_distinct_reviews_and_real_quotes(film_id):
    film = demo.find_film(film_id)
    reviews = demo.reviews_for(film)
    texts = {r.author: f"{r.title} {r.content}" for r in reviews}
    points = find_shared_points(reviews, film["cast"])
    assert points
    for point in points:
        side = "favorable" if point["judgement"] == FAVORABLE else "unfavorable"
        quotes = point[f"{side}_quotes"]
        assert len({q["author"] for q in quotes}) == point[f"{side}_count"] >= 2
        for quote in point["favorable_quotes"] + point["unfavorable_quotes"]:
            assert all(sentence in texts[quote["author"]] for sentence in quote["sentences"])


def test_critics_figures_match_the_readme():
    scores = evaluate_critics()
    assert (scores["films"], scores["films_with_points"]) == (10, 9)
    assert (scores["extracted"], scores["rejected"]) == (162, 1)
    assert (scores["judgements"], scores["wrong"], scores["doubtful"]) == (158, 4, 4)


def test_displayed_points_match_the_manual_review():
    scores = evaluate()
    # Chiffres repris dans le README : les changer ensemble
    assert scores["before"] == [26, 30]
    assert scores["after"] == [21, 21]
    assert scores["quotes"] == [62, 62]


def test_inception_shows_shared_criticism_but_not_the_single_complaint_about_length():
    film = demo.find_film("inception")
    points = _summary(find_shared_points(demo.reviews_for(film), film["cast"]))
    assert ("Personnages", UNFAVORABLE, 0, 2) in points
    assert not any(aspect == "Rythme" for aspect, *_ in points)


def test_a_point_needs_two_reviews_in_the_same_direction():
    points = find_shared_points(_reviews("La musique est superbe.", "La musique est ratée.", "Le montage est réussi."))
    assert points == []


def test_both_sides_are_reported_when_reviews_disagree():
    points = find_shared_points(_reviews(
        "Le scénario est brillant.", "Un scénario original.", "Le scénario est confus.", "Scénario prévisible.",
    ))
    assert _summary(points) == [("Scénario", FAVORABLE, 2, 2), ("Scénario", UNFAVORABLE, 2, 2)]


def test_same_author_or_copied_review_counts_once():
    reviews = [
        Review(author="Margot", source="IMDb", content="La musique est superbe."),
        Review(author="margot", source="SensCritique", content="Une musique magnifique."),
        Review(author="Luc", content="La musique est superbe."),
    ]
    assert find_shared_points(reviews) == []


def test_anonymous_reviews_are_distinct():
    reviews = [Review(content="La musique est superbe."), Review(content="Une musique magnifique.")]
    assert _summary(find_shared_points(reviews)) == [("Musique", FAVORABLE, 2, 0)]


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Le scénario n'est pas réussi.", {("Scénario", UNFAVORABLE)}),
        ("La musique n'est jamais lourde.", {("Musique", FAVORABLE)}),
        ("Des dialogues peu convaincants.", {("Dialogues", UNFAVORABLE)}),
        ("Le scénario est trop parfait.", {("Scénario", UNFAVORABLE)}),
        ("Le scénario est dense mais maîtrisé.", {("Scénario", FAVORABLE)}),
        ("La photographie et la musique sont superbes.",
         {("Image et effets visuels", FAVORABLE), ("Musique", FAVORABLE)}),
        ("Le scénario est confus et les acteurs sont excellents.",
         {("Scénario", UNFAVORABLE), ("Interprétation", FAVORABLE)}),
        # le jugement porte sur le film, pas sur la musique
        ("La musique est jolie, mais le film est ennuyeux.", {("Musique", FAVORABLE)}),
        # opinion attribuée à d'autres
        ("Certains trouveront la musique ratée.", set()),
        # aucun jugement
        ("Le scénario suit deux familles.", set()),
        ("On ne s'ennuie pas du début à la fin, superbe.", set()),
        ("The acting is great but the plot is confusing.",
         {("Interprétation", FAVORABLE), ("Scénario", UNFAVORABLE)}),
    ],
)
def test_judge_sentence(sentence, expected):
    assert judge_sentence(sentence) == expected
