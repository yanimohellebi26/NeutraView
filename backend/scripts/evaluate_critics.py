"""Croise les relevés de dix films avec leur relecture (evaluation/critics_review.json).

    cd backend && python scripts/evaluate_critics.py [--quotes]

`--quotes` affiche chaque jugement avec sa phrase d'origine, pour refaire la relecture.
"""
import json
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "evaluation"


def load():
    return tuple(json.loads((FOLDER / name).read_text(encoding="utf-8")) for name in ("critics.json", "critics_review.json"))


def evaluate():
    data, review = load()
    films = data["films"]
    total = sum(len(film["marks"]) for film in films)
    for title, notes in review["films"].items():
        film = next(f for f in films if f["query"] == title)
        for note in notes:  # une annotation vise un jugement précis : elle échoue s'il a changé
            mark = film["marks"][note["mark"]]
            assert (mark["critic"], mark["aspect"]) == (note["critic"], note["aspect"]), (title, note)
    verdicts = [note["verdict"] for notes in review["films"].values() for note in notes]
    return {
        "films": len(films),
        "films_with_points": sum(film["status"] == "ok" for film in films),
        "extracted": sum(film["extracted"] for film in films),
        "rejected": sum(sum(film["rejected"].values()) for film in films),
        "judgements": total,
        "wrong": verdicts.count("faux"),
        "doubtful": verdicts.count("discutable"),
    }


if __name__ == "__main__":
    if "--quotes" in sys.argv:
        for film in load()[0]["films"]:
            print(f"\n=== {film['query']} ({film['film']['revision_url']})")
            for index, mark in enumerate(film["marks"]):
                print(f"{index:3} {mark['critic']} | {mark['aspect']} | {mark['judgement']}\n    « {mark['quote']} »"
                      f"\n    dans : {mark['context']}")
    for name, value in evaluate().items():
        print(f"{name:18} {value}")
