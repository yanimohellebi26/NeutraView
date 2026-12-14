import os
import sys
from pathlib import Path

# Tests déterministes : mode démo, aucune clé API, même si un .env local existe
# (python-dotenv ne remplace pas une variable déjà définie).
os.environ["NEUTRAVIEW_MODE"] = "demo"
os.environ["OPENAI_API_KEY"] = ""
os.environ["NEUTRAVIEW_USE_T5"] = "0"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
