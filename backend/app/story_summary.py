from typing import Dict, Optional
from datetime import datetime

from openai import AsyncOpenAI


class StorySummarizer:
    def __init__(self, api_key: Optional[str], model: str = "gpt-4o-mini"):
        """Initialise le générateur de résumés ; sans clé, `available` vaut False."""
        self.client = AsyncOpenAI(api_key=api_key) if api_key else None
        self.model = model

    @property
    def available(self) -> bool:
        return self.client is not None

    async def generate_summary(self, title: str, additional_context: Optional[Dict] = None) -> Dict:
        """
        Génère un résumé complet de l'histoire sans spoilers
        
        Args:
            title: Le titre du film/série
            additional_context: Informations supplémentaires optionnelles (année, réalisateur, etc.)
            
        Returns:
            Un dictionnaire contenant les différentes sections du résumé
        """
        if not self.available:
            return {"error": "OPENAI_API_KEY absente : résumé LLM indisponible"}

        try:
            # Construction du prompt
            prompt = self._build_prompt(title, additional_context)

            # Appel à l'API OpenAI
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un expert en analyse cinématographique et littéraire. "
                                                "Ton rôle est de générer des résumés engageants et informatifs "
                                                "sans révéler d'éléments clés de l'intrigue."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Extraction et structuration de la réponse
            summary_text = response.choices[0].message.content or ""
            summary = self._structure_summary(summary_text)
            summary["mode"] = "llm"
            summary["model"] = self.model
            return summary
            
        except Exception as e:
            print(f"Erreur lors de la génération du résumé: {str(e)}")
            return {
                "error": "Impossible de générer le résumé",
                "details": str(e)
            }

    def _build_prompt(self, title: str, additional_context: Optional[Dict] = None) -> str:
        """Construit le prompt pour l'API OpenAI"""
        context_str = ""
        if additional_context:
            context_parts = []
            if "year" in additional_context:
                context_parts.append(f"sorti en {additional_context['year']}")
            if "director" in additional_context:
                context_parts.append(f"réalisé par {additional_context['director']}")
            if "genre" in additional_context:
                context_parts.append(f"de genre {additional_context['genre']}")
            if context_parts:
                context_str = f" ({', '.join(context_parts)})"
        
        return f"""Génère un résumé complet et engageant pour {title}{context_str} en suivant cette structure :

1. Résumé général (sans spoilers) :
   - Présentation du contexte et de l'univers
   - Introduction des personnages principaux
   - Description du ton et de l'ambiance générale

2. Analyse des personnages :
   - Ce que transmettent les personnages principaux
   - Leurs motivations et leurs relations
   - Leur évolution au cours de l'histoire

3. Impact et réception :
   - Impact social ou culturel de l'œuvre
   - Sa réception critique et publique
   - Son influence sur le genre ou l'industrie

4. Guide de visionnage :
   - Leçons et conseils pour apprécier l'œuvre
   - Public cible recommandé
   - Moments clés à apprécier

5. Informations complémentaires :
   - Contexte de création
   - Anecdotes de production
   - Récompenses et distinctions

Le résumé doit être :
- Sans spoilers majeurs
- Engageant et informatif
- Structuré et facile à lire
- Adapté au public francophone"""

    def _structure_summary(self, summary_text: str) -> Dict:
        """Structure le texte du résumé en sections"""
        sections = {
            "general_summary": "",
            "character_analysis": "",
            "impact": "",
            "viewing_guide": "",
            "additional_info": "",
            "generated_at": datetime.now().isoformat()
        }
        
        # Découpage du texte en sections
        current_section = None
        for line in summary_text.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            # Détection des titres de section
            if line.startswith('1.') or "Résumé général" in line:
                current_section = "general_summary"
            elif line.startswith('2.') or "Analyse des personnages" in line:
                current_section = "character_analysis"
            elif line.startswith('3.') or "Impact et réception" in line:
                current_section = "impact"
            elif line.startswith('4.') or "Guide de visionnage" in line:
                current_section = "viewing_guide"
            elif line.startswith('5.') or "Informations complémentaires" in line:
                current_section = "additional_info"
            elif current_section:
                # Ajout du contenu à la section courante
                if sections[current_section]:
                    sections[current_section] += "\n"
                sections[current_section] += line
        
        return sections
