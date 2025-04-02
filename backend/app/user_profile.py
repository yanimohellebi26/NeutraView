from typing import List, Dict, Optional
from datetime import datetime
from collections import Counter
from .models import Review, UserProfile
from .sentiment import SentimentAnalyzer

class UserProfileAnalyzer:
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        
        # Catégories de genres pour l'analyse
        self.genre_categories = {
            "action": {"action", "aventure", "super-héros", "combat"},
            "drame": {"drame", "mélodrame", "tragédie"},
            "comédie": {"comédie", "humour", "parodie"},
            "science-fiction": {"science-fiction", "sf", "futuriste", "space opera"},
            "fantastique": {"fantastique", "fantasy", "magie", "mythologie"},
            "horreur": {"horreur", "thriller", "suspense"},
            "documentaire": {"documentaire", "biopic", "historique"},
            "animation": {"animation", "dessin animé", "anime"}
        }

    def _categorize_genres(self, genres: List[str]) -> Dict[str, float]:
        """Catégorise les genres en grandes familles"""
        category_scores = Counter()
        total_genres = len(genres)
        
        if total_genres == 0:
            return {}
        
        for genre in genres:
            genre_lower = genre.lower()
            for category, keywords in self.genre_categories.items():
                if any(keyword in genre_lower for keyword in keywords):
                    category_scores[category] += 1
        
        # Normalisation des scores
        return {
            category: count / total_genres
            for category, count in category_scores.items()
        }

    def _analyze_writing_style(self, reviews: List[Review]) -> Dict[str, float]:
        """Analyse le style d'écriture des avis"""
        if not reviews:
            return {}
        
        total_reviews = len(reviews)
        style_metrics = {
            "longueur_moyenne": 0.0,
            "vocabulaire_riche": 0.0,
            "structure_formelle": 0.0,
            "emotif": 0.0
        }
        
        # Analyse de la longueur moyenne
        total_words = sum(len(review.content.split()) for review in reviews)
        style_metrics["longueur_moyenne"] = total_words / total_reviews
        
        # Analyse du vocabulaire
        unique_words = set()
        total_words = 0
        for review in reviews:
            words = review.content.lower().split()
            unique_words.update(words)
            total_words += len(words)
        
        style_metrics["vocabulaire_riche"] = len(unique_words) / total_words if total_words > 0 else 0
        
        # Analyse de la structure
        formal_indicators = {"premièrement", "deuxièmement", "en conclusion", "d'une part", "d'autre part"}
        for review in reviews:
            content_lower = review.content.lower()
            if any(indicator in content_lower for indicator in formal_indicators):
                style_metrics["structure_formelle"] += 1
        
        style_metrics["structure_formelle"] /= total_reviews
        
        # Analyse émotionnelle
        emotional_words = {"émouvant", "touchant", "passionnant", "décevant", "frustrant", "exaltant"}
        for review in reviews:
            content_lower = review.content.lower()
            if any(word in content_lower for word in emotional_words):
                style_metrics["emotif"] += 1
        
        style_metrics["emotif"] /= total_reviews
        
        return style_metrics

    def _analyze_review_patterns(self, reviews: List[Review]) -> Dict[str, float]:
        """Analyse les patterns de notation et de critique"""
        if not reviews:
            return {}
        
        total_reviews = len(reviews)
        patterns = {
            "consistance_notes": 0.0,
            "tendance_critique": 0.0,
            "profondeur_analyse": 0.0
        }
        
        # Analyse de la consistance des notes
        ratings = [review.confidence for review in reviews]
        avg_rating = sum(ratings) / total_reviews
        patterns["consistance_notes"] = 1 - (sum(abs(r - avg_rating) for r in ratings) / total_reviews)
        
        # Analyse de la tendance critique
        sentiment_counts = Counter(review.sentiment for review in reviews)
        patterns["tendance_critique"] = sentiment_counts["négatif"] / total_reviews
        
        # Analyse de la profondeur
        long_reviews = sum(1 for review in reviews if len(review.content.split()) > 200)
        patterns["profondeur_analyse"] = long_reviews / total_reviews
        
        return patterns

    def build_user_profile(self, reviews: List[Review], source: str) -> Optional[UserProfile]:
        """Construit un profil utilisateur à partir des avis"""
        if not reviews:
            return None
        
        # Récupération des informations de base
        username = reviews[0].author
        total_reviews = len(reviews)
        
        # Calcul de la note moyenne
        total_rating = sum(review.confidence for review in reviews)
        average_rating = total_rating / total_reviews
        
        # Analyse des sentiments
        sentiment_analysis = self.sentiment_analyzer.analyze_reviews(reviews)
        sentiment_distribution = sentiment_analysis["sentiment_distribution"]
        
        # Extraction des genres
        genres = []
        for review in reviews:
            # Extraction des genres du titre ou du contenu
            # (à adapter selon la source des avis)
            if "genre:" in review.content.lower():
                genre_part = review.content.lower().split("genre:")[1].split("\n")[0]
                genres.extend(genre_part.split(","))
        
        # Catégorisation des genres
        genre_categories = self._categorize_genres(genres)
        favorite_genres = sorted(genre_categories.items(), key=lambda x: x[1], reverse=True)[:3]
        favorite_genres = [genre[0] for genre in favorite_genres]
        
        # Analyse du style d'écriture
        writing_style = self._analyze_writing_style(reviews)
        
        # Analyse des patterns de critique
        review_patterns = self._analyze_review_patterns(reviews)
        
        # Création du profil psychologique
        personality_traits = {
            "critique": review_patterns["tendance_critique"],
            "enthousiaste": 1 - review_patterns["tendance_critique"],
            "neutre": sentiment_distribution["neutre"],
            "détaillé": writing_style["longueur_moyenne"] > 150,
            "analytique": review_patterns["profondeur_analyse"] > 0.5,
            "émotif": writing_style["emotif"] > 0.3,
            "structuré": writing_style["structure_formelle"] > 0.3
        }
        
        return UserProfile(
            username=username,
            source=source,
            total_reviews=total_reviews,
            average_rating=average_rating,
            sentiment_distribution=sentiment_distribution,
            favorite_genres=favorite_genres,
            review_history=reviews,
            personality_traits=personality_traits
        )

    def update_user_profile(self, profile: UserProfile, new_reviews: List[Review]) -> UserProfile:
        """Met à jour un profil utilisateur avec de nouveaux avis"""
        if not new_reviews:
            return profile
        
        # Fusion des anciens et nouveaux avis
        all_reviews = profile.review_history + new_reviews
        
        # Reconstruction du profil
        return self.build_user_profile(all_reviews, profile.source)
