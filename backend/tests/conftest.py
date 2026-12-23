import os
import sys
from pathlib import Path

# Tests déterministes : aucune clé, même si un .env local existe (python-dotenv ne
# remplace pas une variable déjà définie). Les appels au modèle et à Wikipédia sont simulés.
os.environ["VERTEX_API_KEY"] = ""
os.environ["WIKIPEDIA_CONTACT"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
