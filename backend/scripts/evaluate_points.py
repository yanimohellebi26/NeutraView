"""Compare les points partagés à la relecture manuelle (evaluation/shared_points.json).

    cd backend && python scripts/evaluate_points.py [--quotes]

`--quotes` affiche chaque point avec ses citations, pour refaire la relecture.
"""
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app import demo  # noqa: E402
from app.shared_points import FAVORABLE, find_shared_points  # noqa: E402

ANNOTATIONS = BACKEND / "evaluation" / "shared_points.json"


def supporting_quotes(point):
    return point["favorable_quotes" if point["judgement"] == FAVORABLE else "unfavorable_quotes"]


def current_points(film_id):
    """{(aspect, jugement): numéros des avis cités} pour un film de démo."""
    film = demo.find_film(film_id)
    return {
        (p["aspect"], p["judgement"]): sorted(int(q["author"].rsplit("_", 1)[1]) for q in supporting_quotes(p))
        for p in find_shared_points(demo.reviews_for(film), film["cast"])
    }


def evaluate():
    """Précision relue des deux méthodes ; échoue si un point affiché n'a pas été relu."""
    data = json.loads(ANNOTATIONS.read_text(encoding="utf-8"))
    result = {"before": [0, 0], "after": [0, 0], "quotes": [0, 0], "missed": len(data["missed_by_current_method"])}
    for film in demo.list_films():
        for item in data["previous_method"][film["id"]]:
            result["before"][0] += len(item["shared"])
            result["before"][1] += len(item["shared"]) + len(item["not_shared"])
        annotated = data["current_method"][film["id"]]
        reviewed = {(a["aspect"], a["judgement"]): a["reviews"] for a in annotated}
        if reviewed != current_points(film["id"]):
            raise SystemExit(f"{film['id']} : les points affichés ont changé, relecture à refaire.")
        for item in annotated:
            valid = len(item["reviews"]) - len(item["wrong"])
            result["after"][0] += valid >= 2
            result["after"][1] += 1
            result["quotes"][0] += valid
            result["quotes"][1] += len(item["reviews"])
    return result


def print_quotes():
    for item in demo.list_films():
        film = demo.find_film(item["id"])
        print(f"\n=== {film['title']}")
        for point in find_shared_points(demo.reviews_for(film), film["cast"]):
            print(f"\n{point['aspect']} [{point['judgement']}] "
                  f"{point['favorable_count']} pour, {point['unfavorable_count']} contre")
            for quote in supporting_quotes(point):
                print(f"  - {quote['author']} ({quote['rating']}) : {' / '.join(quote['sentences'])}")


if __name__ == "__main__":
    if "--quotes" in sys.argv:
        print_quotes()
    scores = evaluate()
    print("Jugements présentés comme partagés et qui le sont vraiment :")
    print("  ancienne méthode (mots communs)  : {}/{}".format(*scores["before"]))
    print("  méthode actuelle (par aspect)    : {}/{}".format(*scores["after"]))
    print("Citations qui soutiennent leur point : {}/{}".format(*scores["quotes"]))
    print(f"Points partagés relevés à la lecture mais manqués : {scores['missed']}")
