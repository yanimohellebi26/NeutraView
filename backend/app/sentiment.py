from typing import Dict, List
from .models import Review, UserProfile
import re
from collections import Counter

class SentimentAnalyzer:
    def __init__(self):
        # Mots-clés pour l'analyse de sentiment
        self.positive_words = {
            'excellent', 'superbe', 'magnifique', 'génial', 'formidable', 'parfait',
            'merveilleux', 'exceptionnel', 'remarquable', 'brillant', 'fantastique',
            'incroyable', 'extraordinaire', 'sublime', 'impressionnant', 'émouvant',
            'touchant', 'captivant', 'addictif', 'addictif', 'addictif', 'addictif'
        }
        
        self.negative_words = {
            'mauvais', 'nul', 'décevant', 'ennuyeux', 'raté', 'désastreux',
            'horrible', 'affreux', 'terrible', 'pitoyable', 'désastreux',
            'déplorable', 'insupportable', 'inintéressant', 'bâclé', 'mal fait',
            'incohérent', 'confus', 'lent', 'trop long', 'trop court'
        }
        
        self.neutral_words = {
            'correct', 'moyen', 'passable', 'acceptable', 'standard', 'classique',
            'traditionnel', 'conventionnel', 'habituel', 'ordinaire', 'normal',
            'classique', 'classique', 'classique', 'classique', 'classique'
        }

    def analyze_review(self, review: Review, user_profile: UserProfile = None) -> Dict:
        """Analyse le sentiment d'un avis en tenant compte du profil utilisateur"""
        # Nettoyage du texte
        text = review.content.lower()
        text = re.sub(r'[^\w\s]', '', text)
        words = text.split()
        
        # Comptage des mots
        word_counts = Counter(words)
        
        # Calcul des scores bruts
        positive_score = sum(word_counts[word] for word in self.positive_words)
        negative_score = sum(word_counts[word] for word in self.negative_words)
        neutral_score = sum(word_counts[word] for word in self.neutral_words)
        
        # Ajustement basé sur le profil utilisateur
        if user_profile:
            # Ajustement selon la tendance de l'utilisateur
            if user_profile.personality_traits["critique"] > 0.6:
                positive_score *= 0.8
                negative_score *= 1.2
            elif user_profile.personality_traits["enthousiaste"] > 0.6:
                positive_score *= 1.2
                negative_score *= 0.8
            
            # Ajustement selon la longueur moyenne des avis
            avg_review_length = sum(len(r.content.split()) for r in user_profile.review_history) / len(user_profile.review_history)
            current_length = len(words)
            if current_length > avg_review_length * 1.5:
                # Avis plus long que la moyenne -> plus de poids
                positive_score *= 1.1
                negative_score *= 1.1
        
        # Calcul du sentiment final
        total_score = positive_score + negative_score + neutral_score
        if total_score == 0:
            return {
                "sentiment": "neutre",
                "confidence": 0.0,
                "scores": {
                    "positif": 0.0,
                    "négatif": 0.0,
                    "neutre": 1.0
                }
            }
        
        scores = {
            "positif": positive_score / total_score,
            "négatif": negative_score / total_score,
            "neutre": neutral_score / total_score
        }
        
        # Détermination du sentiment dominant
        max_sentiment = max(scores.items(), key=lambda x: x[1])
        confidence = max_sentiment[1]
        
        return {
            "sentiment": max_sentiment[0],
            "confidence": confidence,
            "scores": scores
        }

    def analyze_reviews(self, reviews: List[Review], user_profiles: Dict[str, UserProfile] = None) -> Dict:
        """Analyse les sentiments d'une liste d'avis"""
        if not reviews:
            return {
                "overall_sentiment": "neutre",
                "confidence": 0.0,
                "sentiment_distribution": {
                    "positif": 0.0,
                    "négatif": 0.0,
                    "neutre": 1.0
                },
                "detailed_analysis": []
            }
        
        detailed_analysis = []
        sentiment_counts = {"positif": 0, "négatif": 0, "neutre": 0}
        total_confidence = 0.0
        
        for review in reviews:
            user_profile = user_profiles.get(review.author) if user_profiles else None
            analysis = self.analyze_review(review, user_profile)
            
            detailed_analysis.append({
                "review_id": review.id,
                "author": review.author,
                "sentiment": analysis["sentiment"],
                "confidence": analysis["confidence"],
                "scores": analysis["scores"]
            })
            
            sentiment_counts[analysis["sentiment"]] += 1
            total_confidence += analysis["confidence"]
        
        # Calcul des pourcentages
        total_reviews = len(reviews)
        sentiment_distribution = {
            sentiment: count / total_reviews
            for sentiment, count in sentiment_counts.items()
        }
        
        # Détermination du sentiment global
        max_sentiment = max(sentiment_distribution.items(), key=lambda x: x[1])
        overall_confidence = total_confidence / total_reviews
        
        return {
            "overall_sentiment": max_sentiment[0],
            "confidence": overall_confidence,
            "sentiment_distribution": sentiment_distribution,
            "detailed_analysis": detailed_analysis
        }
