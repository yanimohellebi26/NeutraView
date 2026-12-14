import math
import re
from collections import Counter, defaultdict
from typing import Dict, List

from .models import Review, UserProfile
from .sentiment import SentimentAnalyzer


class NeutralSummaryGenerator:
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()

        # Mots à exclure du résumé
        self.stop_words = {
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
            'film', 'films', 'the', 'and', 'this', 'that', 'with', 'movie',
        }

    def _extract_key_points(self, reviews: List[Review], user_profiles: Dict[str, UserProfile] = None) -> Dict:
        """Extrait les points clés des avis"""
        # Analyse des sentiments
        sentiment_analysis = self.sentiment_analyzer.analyze_reviews(reviews, user_profiles)

        # Extraction des phrases et des mots
        sentences = []
        word_freq = defaultdict(int)

        for review in reviews:
            # Découpage en phrases avant de retirer la ponctuation
            for raw_sentence in re.split(r'(?<=[.!?])\s+', review.content):
                raw_sentence = raw_sentence.strip()
                if raw_sentence:
                    sentences.append(raw_sentence)

            # Comptage des mots, une seule fois par avis : un mot cité par
            # plusieurs personnes pèse plus qu'un mot répété par une seule.
            text = re.sub(r'[^\w\s]', ' ', review.content.lower())
            for word in set(text.split()):
                if word not in self.stop_words and len(word) > 2:
                    word_freq[word] += 1

        # Tri des mots par fréquence (puis ordre alphabétique pour la stabilité)
        sorted_words = sorted(word_freq.items(), key=lambda x: (-x[1], x[0]))
        top_words = [word for word, count in sorted_words if count >= 2][:20]

        # Extraction des phrases pertinentes, les plus représentatives d'abord
        scored_sentences = []
        for sentence in sentences:
            words = set(re.sub(r'[^\w\s]', ' ', sentence.lower()).split())
            score = sum(1 for word in top_words if word in words)
            if score >= 2:  # Au moins 2 mots partagés avec d'autres avis
                scored_sentences.append((score, sentence))
        scored_sentences.sort(key=lambda x: -x[0])
        relevant_sentences = [sentence for _, sentence in scored_sentences]

        return {
            "top_words": top_words,
            "relevant_sentences": relevant_sentences,
            "sentiment_analysis": sentiment_analysis
        }

    def generate_summary(self, reviews: List[Review], user_profiles: Dict[str, UserProfile] = None) -> Dict:
        """Génère un résumé neutre basé sur les avis"""
        if not reviews:
            return {
                "summary": "Aucun avis disponible pour générer un résumé.",
                "sentiment_distribution": {"positif": 0.0, "négatif": 0.0, "neutre": 0.0},
                "dominant_sentiment": "neutre",
                "key_points": {"top_words": [], "relevant_sentences": []},
                "sentiment_analysis": {
                    "overall_sentiment": "neutre",
                    "confidence": 0.0,
                    "sentiment_distribution": {
                        "positif": 0.0,
                        "négatif": 0.0,
                        "neutre": 1.0
                    }
                }
            }

        # Extraction des points clés
        key_points = self._extract_key_points(reviews, user_profiles)

        # Génération du résumé
        summary_parts = []

        # Introduction : répartition des sentiments portés par les avis
        # (déduits de la note quand elle existe, du lexique sinon)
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
            summary_parts.append(
                f"Les avis sont majoritairement {dominant}s ({percents[dominant]} %)."
            )
        else:
            summary_parts.append(
                "Les avis sont partagés : "
                f"{percents['positif']} % positifs, {percents['négatif']} % négatifs, "
                f"{percents['neutre']} % neutres."
            )

        # Ajout des points clés
        if key_points["relevant_sentences"]:
            summary_parts.append("Parmi les points fréquemment mentionnés :")
            for sentence in key_points["relevant_sentences"][:5]:  # Limite à 5 phrases
                summary_parts.append(f"- {sentence}")

        # Ajout des mots-clés
        if key_points["top_words"]:
            summary_parts.append("\nMots-clés récurrents :")
            summary_parts.append(", ".join(key_points["top_words"][:10]))

        return {
            "summary": "\n".join(summary_parts),
            "sentiment_distribution": distribution,
            "dominant_sentiment": dominant,
            "sentiment_analysis": key_points["sentiment_analysis"],
            "key_points": {
                "top_words": key_points["top_words"],
                "relevant_sentences": key_points["relevant_sentences"]
            }
        }
