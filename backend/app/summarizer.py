"""Résumé abstractif des avis avec T5 (optionnel).

torch et transformers ne sont importés qu'à l'instanciation : le backend tourne
sans eux (résumé extractif de neutral_summary.py). Pour activer T5 :
`pip install -r requirements-ml.txt` puis `NEUTRAVIEW_USE_T5=1`.
"""
from typing import List, Dict
from .models import Review
import re

class ReviewSummarizer:
    def __init__(self, model_name: str = "t5-base"):
        import torch
        from transformers import T5Tokenizer, T5ForConditionalGeneration

        self._torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = T5Tokenizer.from_pretrained(model_name)
        self.model = T5ForConditionalGeneration.from_pretrained(model_name).to(self.device)
        
        # Paramètres de génération
        self.generation_config = {
            "max_length": 150,
            "min_length": 30,
            "num_beams": 4,
            "length_penalty": 2.0,
            "no_repeat_ngram_size": 3,
            "early_stopping": True
        }

    def _preprocess_text(self, text: str) -> str:
        """Prétraite le texte pour la génération de résumé"""
        # Nettoyage du texte
        text = re.sub(r'\s+', ' ', text)  # Suppression des espaces multiples
        text = text.strip()
        
        # Ajout du préfixe pour T5
        return f"summarize: {text}"

    def _chunk_text(self, text: str, max_length: int = 512) -> List[str]:
        """Découpe le texte en chunks de taille appropriée"""
        words = text.split()
        chunks = []
        current_chunk = []
        current_length = 0
        
        for word in words:
            word_length = len(self.tokenizer.encode(word)) + 1  # +1 pour l'espace
            if current_length + word_length > max_length:
                chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_length = word_length
            else:
                current_chunk.append(word)
                current_length += word_length
        
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks

    def summarize_single_review(self, review: Review) -> str:
        """Génère un résumé pour un seul avis"""
        return self.summarize_text(review.content)

    def summarize_text(self, raw_text: str) -> str:
        """Génère un résumé pour un texte brut"""
        # Prétraitement du texte
        text = self._preprocess_text(raw_text)
        
        # Tokenization
        inputs = self.tokenizer(text, return_tensors="pt", max_length=512, truncation=True).to(self.device)
        
        # Génération du résumé
        summary_ids = self.model.generate(
            inputs["input_ids"],
            **self.generation_config
        )
        
        # Décodage du résumé
        summary = self.tokenizer.decode(summary_ids[0], skip_special_tokens=True)
        return summary

    def summarize_reviews(self, reviews: List[Review], user_profiles: Dict[str, Dict] = None) -> Dict:
        """Génère un résumé global des avis en tenant compte des profils utilisateurs"""
        if not reviews:
            return {
                "summary": "Aucun avis disponible pour générer un résumé.",
                "sentiment_distribution": {
                    "positif": 0.0,
                    "négatif": 0.0,
                    "neutre": 1.0
                }
            }
        
        # Regroupement des avis par sentiment
        sentiment_groups = {
            "positif": [],
            "négatif": [],
            "neutre": []
        }
        
        for review in reviews:
            sentiment_groups[review.sentiment].append(review)
        
        # Génération des résumés par groupe de sentiment
        summaries = {}
        for sentiment, group_reviews in sentiment_groups.items():
            if not group_reviews:
                summaries[sentiment] = f"Aucun avis {sentiment}."
                continue
            
            # Concaténation des avis du groupe
            combined_text = "\n".join(review.content for review in group_reviews)
            
            # Découpage en chunks si nécessaire
            chunks = self._chunk_text(combined_text)
            
            # Génération des résumés pour chaque chunk
            chunk_summaries = []
            for chunk in chunks:
                chunk_summary = self.summarize_text(chunk)
                chunk_summaries.append(chunk_summary)
            
            # Combinaison des résumés des chunks
            summaries[sentiment] = " ".join(chunk_summaries)
        
        # Calcul de la distribution des sentiments
        total_reviews = len(reviews)
        sentiment_distribution = {
            sentiment: len(group) / total_reviews
            for sentiment, group in sentiment_groups.items()
        }
        
        # Génération du résumé global
        overall_summary = self._generate_overall_summary(summaries, sentiment_distribution)
        
        return {
            "summary": overall_summary,
            "sentiment_distribution": sentiment_distribution,
            "detailed_summaries": summaries
        }

    def _generate_overall_summary(self, summaries: Dict[str, str], sentiment_distribution: Dict[str, float]) -> str:
        """Génère un résumé global à partir des résumés par sentiment"""
        # Détermination du sentiment dominant
        dominant_sentiment = max(sentiment_distribution.items(), key=lambda x: x[1])[0]
        
        # Construction du résumé
        summary_parts = []
        
        # Introduction
        if sentiment_distribution[dominant_sentiment] > 0.6:
            if dominant_sentiment == "positif":
                summary_parts.append("Les avis sont majoritairement positifs.")
            elif dominant_sentiment == "négatif":
                summary_parts.append("Les avis sont majoritairement négatifs.")
            else:
                summary_parts.append("Les avis sont généralement neutres.")
        else:
            summary_parts.append("Les avis présentent des opinions variées.")
        
        # Ajout des résumés détaillés
        for sentiment, summary in summaries.items():
            if sentiment_distribution[sentiment] > 0.2:  # Seuil de 20% pour inclure un sentiment
                if sentiment == "positif":
                    summary_parts.append("\nPoints positifs :")
                elif sentiment == "négatif":
                    summary_parts.append("\nPoints négatifs :")
                else:
                    summary_parts.append("\nPoints neutres :")
                summary_parts.append(summary)
        
        return "\n".join(summary_parts)
