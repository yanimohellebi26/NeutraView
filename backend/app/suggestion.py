from typing import Dict, List, Optional
import openai
from datetime import datetime

class SuggestionGenerator:
    def __init__(self, api_key: str):
        """Initialise le générateur de suggestions avec la clé API OpenAI"""
        openai.api_key = api_key
        self.model = "gpt-4"  # Utilisation de GPT-4 pour des recommandations plus pertinentes

    async def generate_recommendations(self, prompt: str, user_preferences: Optional[Dict] = None) -> Dict:
        """
        Génère des recommandations basées sur le prompt de l'utilisateur
        
        Args:
            prompt: Description de ce que l'utilisateur recherche
            user_preferences: Préférences optionnelles de l'utilisateur (genres favoris, plateformes disponibles, etc.)
            
        Returns:
            Un dictionnaire contenant les recommandations et leur analyse
        """
        try:
            # Construction du prompt
            full_prompt = self._build_prompt(prompt, user_preferences)
            
            # Appel à l'API OpenAI
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un expert en recommandations culturelles. "
                                                "Ton rôle est de suggérer des œuvres pertinentes "
                                                "basées sur les préférences de l'utilisateur."},
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Extraction et structuration de la réponse
            response_text = response.choices[0].message.content
            return self._structure_recommendations(response_text)
            
        except Exception as e:
            print(f"Erreur lors de la génération des recommandations: {str(e)}")
            return {
                "error": "Impossible de générer les recommandations",
                "details": str(e)
            }

    def _build_prompt(self, prompt: str, user_preferences: Optional[Dict] = None) -> str:
        """Construit le prompt pour l'API OpenAI"""
        preferences_str = ""
        if user_preferences:
            preferences_parts = []
            if "favorite_genres" in user_preferences:
                genres = ", ".join(user_preferences["favorite_genres"])
                preferences_parts.append(f"genres préférés: {genres}")
            if "available_platforms" in user_preferences:
                platforms = ", ".join(user_preferences["available_platforms"])
                preferences_parts.append(f"plateformes disponibles: {platforms}")
            if "recent_watched" in user_preferences:
                recent = ", ".join(user_preferences["recent_watched"][:3])
                preferences_parts.append(f"récemment regardé: {recent}")
            if preferences_parts:
                preferences_str = f"\nPréférences utilisateur: {', '.join(preferences_parts)}"
        
        return f"""Analyse la demande suivante et propose des recommandations pertinentes :

Demande de l'utilisateur: {prompt}{preferences_str}

Génère une réponse structurée avec :

1. Analyse de la demande :
   - Type d'histoire recherchée
   - Éléments clés mentionnés
   - Ambiance souhaitée

2. Recommandations (3-5 œuvres) :
   Pour chaque œuvre :
   - Titre et année
   - Format (film, série, anime, livre)
   - Courte description sans spoilers
   - Plateformes de diffusion si disponibles
   - Points forts correspondant à la demande

3. Justification des choix :
   - Pourquoi ces œuvres correspondent à la demande
   - Points communs entre les recommandations
   - Variété des propositions

La réponse doit être :
- Pertinente et personnalisée
- Sans spoilers majeurs
- Inclure des œuvres variées
- Mentionner les plateformes de diffusion"""

    def _structure_recommendations(self, response_text: str) -> Dict:
        """Structure la réponse en sections"""
        sections = {
            "analysis": "",
            "recommendations": [],
            "justification": "",
            "generated_at": datetime.now().isoformat()
        }
        
        current_section = None
        current_recommendation = {}
        
        for line in response_text.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            # Détection des sections principales
            if "1. Analyse de la demande" in line or line.startswith("1."):
                current_section = "analysis"
            elif "2. Recommandations" in line or line.startswith("2."):
                current_section = "recommendations"
            elif "3. Justification" in line or line.startswith("3."):
                current_section = "justification"
            
            # Traitement des recommandations
            elif current_section == "recommendations":
                if line.startswith("- ") or line.startswith("* "):
                    if current_recommendation:
                        sections["recommendations"].append(current_recommendation)
                    current_recommendation = {"title": line[2:].strip()}
                elif ":" in line and current_recommendation:
                    key, value = line.split(":", 1)
                    current_recommendation[key.strip().lower()] = value.strip()
            
            # Traitement des autres sections
            elif current_section in ["analysis", "justification"]:
                if sections[current_section]:
                    sections[current_section] += "\n"
                sections[current_section] += line
        
        # Ajout de la dernière recommandation
        if current_recommendation:
            sections["recommendations"].append(current_recommendation)
        
        return sections
