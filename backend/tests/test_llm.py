"""Appels LLM : comportement sans clé et traitement des réponses (client simulé)."""
import asyncio
import json
from types import SimpleNamespace

from app.story_summary import StorySummarizer
from app.suggestion import SuggestionGenerator


class FakeCompletions:
    def __init__(self, content):
        self.content = content
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def fake_client(content):
    completions = FakeCompletions(content)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def test_generators_without_key_are_unavailable():
    assert StorySummarizer(None).available is False
    assert SuggestionGenerator("").available is False
    result = asyncio.run(SuggestionGenerator(None).generate_recommendations("un thriller"))
    assert "error" in result


def test_suggestions_parse_json_answer():
    generator = SuggestionGenerator(None, model="modele-test")
    answer = {
        "analysis": "Thriller psychologique.",
        "recommendations": [
            {"title": "Memento", "year": 2000, "format": "film", "description": "…", "platforms": None},
            {"year": 1999},
        ],
        "justification": "Récits non linéaires.",
    }
    generator.client, completions = fake_client(json.dumps(answer))
    result = asyncio.run(generator.generate_recommendations("un film qui joue avec la mémoire"))
    assert result["mode"] == "llm" and result["model"] == "modele-test"
    assert result["recommendations"] == [
        {"title": "Memento", "year": "2000", "format": "film", "description": "…"}
    ]
    assert completions.calls[0]["response_format"] == {"type": "json_object"}


def test_suggestions_fall_back_to_text_parsing():
    generator = SuggestionGenerator(None)
    generator.client, _ = fake_client("pas du JSON")
    result = asyncio.run(generator.generate_recommendations("une comédie"))
    assert result["mode"] == "llm"
    assert isinstance(result["recommendations"], list)


def test_story_summary_is_split_into_sections():
    summarizer = StorySummarizer(None, model="modele-test")
    text = "1. Résumé général\nUn voleur de rêves.\n2. Analyse des personnages\nCobb, hanté.\n"
    summarizer.client, completions = fake_client(text)
    result = asyncio.run(summarizer.generate_summary("Inception", {"year": 2010}))
    assert result["general_summary"] == "Un voleur de rêves."
    assert result["character_analysis"] == "Cobb, hanté."
    assert result["mode"] == "llm"
    assert "sorti en 2010" in completions.calls[0]["messages"][1]["content"]
