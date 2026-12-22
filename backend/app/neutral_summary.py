import math
import re
from collections import Counter
from typing import Dict, Iterable, List

from .models import Review
from .sentiment import SentimentAnalyzer
from .shared_points import FAVORABLE, find_shared_points

# Mots à exclure des mots-clés
STOP_WORDS = {
    'le', 'la', 'les', 'un', 'une', 'des', 'ce', 'cette', 'ces',
    'mon', 'ton', 'son', 'ma', 'ta', 'sa', 'mes', 'tes', 'ses',
    'notre', 'votre', 'leur', 'nos', 'vos', 'leurs',
    'je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'elles',
    'me', 'te', 'se', 'y', 'en', 'là', 'ici', 'là-bas',
    'et', 'ou', 'mais', 'donc', 'or', 'ni', 'car',
    'à', 'de', 'pour', 'par', 'avec', 'sans', 'sous', 'sur',
    'dans', 'entre', 'vers', 'dès', 'depuis', 'jusque',
    'avant', 'après', 'pendant', 'durant', 'tandis', 'que',
    'très', 'trop', 'peu', 'beaucoup', 'assez', 'toujours',
    'jamais', 'souvent', 'rarement', 'parfois', 'quelquefois',
    # verbes auxiliaires, relatifs et mots-outils fréquents
    'est', 'sont', 'été', 'être', 'avoir', 'ont', 'fait', 'qui', 'quoi',
    'dont', 'où', 'pas', 'plus', 'moins', 'tout', 'tous', 'toute', 'toutes',
    'aux', 'du', 'au', 'cet', 'comme', 'aussi', 'bien', 'reste', 'restent',
    'chaque', 'film', 'films', 'the', 'and', 'this', 'that', 'with', 'movie',
}
# Expressions comptées comme un seul mot-clé
COMPOUNDS = ("mise en scène", "effets visuels")


def _keywords(reviews: List[Review]) -> List[str]:
    """Mots présents dans au moins deux avis, comptés une fois par avis."""
    counts: Counter = Counter()
    for review in reviews:
        text = review.content.lower()
        for compound in COMPOUNDS:
            text = text.replace(compound, compound.replace(" ", "_"))
        words = set(re.sub(r"[^\w\s]", " ", text).split())
        counts.update(w.replace("_", " ") for w in words if w not in STOP_WORDS and len(w) > 2)
    # Tri par fréquence, puis alphabétique pour la stabilité
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, count in ranked if count >= 2][:20]


def _point_line(point: Dict) -> str:
    return f"- {point['aspect']} : {point['favorable_count']} avis pour, {point['unfavorable_count']} contre"


class NeutralSummaryGenerator:
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()

    def generate_summary(self, reviews: List[Review], cast: Iterable[str] = ()) -> Dict:
        """Résumé neutre : répartition des sentiments, points partagés, mots-clés.

        `cast` : noms des interprètes, s'ils sont connus (voir `find_shared_points`).
        """
        if not reviews:
            return {
                "summary": "Aucun avis disponible pour générer un résumé.",
                "sentiment_distribution": {"positif": 0.0, "négatif": 0.0, "neutre": 0.0},
                "dominant_sentiment": "neutre",
                "key_points": {"top_words": [], "shared_points": []},
                "sentiment_analysis": self.sentiment_analyzer.analyze_reviews([]),
            }

        # Répartition des sentiments portés par les avis
        counts = Counter(review.sentiment for review in reviews)
        distribution = {
            label: round(counts.get(label, 0) / len(reviews), 3)
            for label in ("positif", "négatif", "neutre")
        }
        dominant = max(distribution, key=distribution.get)
        # Arrondi au demi supérieur, comme Math.round côté frontend (round() de Python
        # arrondit 62,5 à 62 et le frontend afficherait 63 %)
        percents = {label: math.floor(share * 100 + 0.5) for label, share in distribution.items()}

        if distribution[dominant] >= 0.6:
            summary_parts = [f"Les avis sont majoritairement {dominant}s ({percents[dominant]} %)."]
        else:
            summary_parts = [
                "Les avis sont partagés : "
                f"{percents['positif']} % positifs, {percents['négatif']} % négatifs, "
                f"{percents['neutre']} % neutres."
            ]

        points = find_shared_points(reviews, cast)
        praised = [p for p in points if p["judgement"] == FAVORABLE]
        criticised = [p for p in points if p["judgement"] != FAVORABLE]
        for heading, side in (("Appréciés par plusieurs avis :", praised), ("Critiqués par plusieurs avis :", criticised)):
            if side:
                summary_parts += [heading, *map(_point_line, side)]

        keywords = _keywords(reviews)
        if keywords:
            summary_parts += ["\nMots-clés récurrents :", ", ".join(keywords[:10])]

        return {
            "summary": "\n".join(summary_parts),
            "sentiment_distribution": distribution,
            "dominant_sentiment": dominant,
            "sentiment_analysis": self.sentiment_analyzer.analyze_reviews(reviews),
            "key_points": {"top_words": keywords, "shared_points": points},
        }
