from typing import List, Dict
from .models import Review
from .sentiment import SentimentAnalyzer
from collections import defaultdict
import re

class NeutralSummaryGenerator:
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        
        # Mots à exclure du résumé
        self.stop_words = {
            'le', 'la', 'les', 'un', 'une', 'des', 'ce', 'cette', 'ces',
            'mon', 'ton', 'son', 'ma', 'ta', 'sa', 'mes', 'tes', 'ses',
            'notre', 'votre', 'leur', 'nos', 'vos', 'leurs',
            'je', 'tu', 'il', 'elle', 'nous', 'vous', 'ils', 'elles',
            'me', 'te', 'se', 'nous', 'vous', 'leur',
            'y', 'en', 'là', 'ici', 'là-bas',
            'et', 'ou', 'mais', 'donc', 'or', 'ni', 'car',
            'à', 'de', 'pour', 'par', 'avec', 'sans', 'sous', 'sur',
            'dans', 'entre', 'vers', 'en', 'dès', 'depuis', 'jusque',
            'avant', 'après', 'pendant', 'durant', 'tandis', 'que',
            'très', 'trop', 'peu', 'beaucoup', 'assez', 'toujours',
            'jamais', 'souvent', 'rarement', 'parfois', 'quelquefois'
        }

    def _extract_key_points(self, reviews: List[Review], user_profiles: Dict[str, UserProfile] = None) -> Dict:
        """Extrait les points clés des avis"""
        # Analyse des sentiments
        sentiment_analysis = self.sentiment_analyzer.analyze_reviews(reviews, user_profiles)
        
        # Extraction des phrases et des mots
        sentences = []
        word_freq = defaultdict(int)
        
        for review in reviews:
            # Nettoyage du texte
            text = review.content.lower()
            text = re.sub(r'[^\w\s]', ' ', text)
            
            # Extraction des phrases
            review_sentences = re.split(r'[.!?]+', text)
            sentences.extend([s.strip() for s in review_sentences if s.strip()])
            
            # Comptage des mots
            words = text.split()
            for word in words:
                if word not in self.stop_words and len(word) > 2:
                    word_freq[word] += 1
        
        # Tri des mots par fréquence
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        top_words = [word for word, _ in sorted_words[:20]]
        
        # Extraction des phrases pertinentes
        relevant_sentences = []
        for sentence in sentences:
            # Score basé sur la présence de mots fréquents
            score = sum(1 for word in top_words if word in sentence.split())
            if score >= 2:  # Au moins 2 mots fréquents
                relevant_sentences.append(sentence)
        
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
        
        # Introduction avec le sentiment global
        sentiment = key_points["sentiment_analysis"]["overall_sentiment"]
        confidence = key_points["sentiment_analysis"]["confidence"]
        
        if confidence > 0.7:
            if sentiment == "positif":
                summary_parts.append("Les avis sont majoritairement positifs.")
            elif sentiment == "négatif":
                summary_parts.append("Les avis sont majoritairement négatifs.")
            else:
                summary_parts.append("Les avis sont partagés.")
        else:
            summary_parts.append("Les avis présentent des opinions variées.")
        
        # Ajout des points clés
        if key_points["relevant_sentences"]:
            summary_parts.append("Parmi les points fréquemment mentionnés :")
            for sentence in key_points["relevant_sentences"][:5]:  # Limite à 5 phrases
                summary_parts.append(f"- {sentence.capitalize()}")
        
        # Ajout des mots-clés
        if key_points["top_words"]:
            summary_parts.append("\nMots-clés récurrents :")
            summary_parts.append(", ".join(key_points["top_words"][:10]))
        
        return {
            "summary": "\n".join(summary_parts),
            "sentiment_analysis": key_points["sentiment_analysis"],
            "key_points": {
                "top_words": key_points["top_words"],
                "relevant_sentences": key_points["relevant_sentences"]
            }
        }
