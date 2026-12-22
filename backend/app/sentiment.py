"""Sentiment d'un avis : la note si elle existe, sinon le lexique, sinon « indéterminé »."""
from typing import Dict, Optional

from .lexicon import count_judgements, fold

UNDETERMINED = "indéterminé"
LABELS = ("positif", "négatif", "neutre")


def sentiment_from_rating(rating: Optional[float], scale: float = 10.0) -> Optional[Dict]:
    """Déduit le sentiment d'une note (sur `scale`) : ≥ 70 % positif, ≤ 40 % négatif.

    La confiance (0-100) croît avec l'écart à la note médiane.
    """
    if rating is None or scale <= 0:
        return None
    ratio = rating / scale
    if ratio >= 0.7:
        sentiment = "positif"
    elif ratio <= 0.4:
        sentiment = "négatif"
    else:
        sentiment = "neutre"
    confidence = round(min(abs(ratio - 0.5) * 200, 100.0), 1)
    return {"sentiment": sentiment, "confidence": confidence}


def sentiment_from_text(text: str) -> Optional[str]:
    """Sens dominant des mots de jugement ; None si le lexique n'en reconnaît aucun."""
    favorable, unfavorable = count_judgements(fold(text))
    if favorable == unfavorable:
        return "neutre" if favorable else None
    return "positif" if favorable > unfavorable else "négatif"


def classify(rating: Optional[float], scale: float, text: str) -> Dict:
    """Champs `sentiment`, `confidence` et `sentiment_source` d'un avis.

    Un avis sans note ni mot de jugement est « indéterminé » : il n'entre pas dans la
    répartition, au lieu d'y gonfler les avis neutres. La confiance ne vaut que pour une note.
    """
    rated = sentiment_from_rating(rating, scale)
    if rated:
        return {**rated, "sentiment_source": "note"}
    sentiment = sentiment_from_text(text)
    if sentiment:
        return {"sentiment": sentiment, "confidence": 0.0, "sentiment_source": "lexique"}
    return {"sentiment": UNDETERMINED, "confidence": 0.0, "sentiment_source": "aucune"}
