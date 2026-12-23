"""Client Gemini (Vertex AI), réponses JSON sous schéma. La clé reste côté serveur."""
import json
from typing import Dict, Optional

import httpx

from . import config

HOST = "https://aiplatform.googleapis.com/v1"


class LLMError(RuntimeError):
    """Le modèle n'a pas répondu, ou pas dans le format demandé."""


class Gemini:
    def __init__(self, api_key: str = "", project: str = "", location: str = "global",
                 model: str = "gemini-3.5-flash", timeout: float = 20, client: Optional[httpx.AsyncClient] = None):
        self._key, self.model, self._timeout, self._client = api_key, model, timeout, client
        scope = f"projects/{project}/locations/{location}/" if project else ""
        self._url = f"{HOST}/{scope}publishers/google/models/{model}:generateContent"

    @classmethod
    def from_config(cls) -> "Gemini":
        return cls(config.VERTEX_API_KEY, config.VERTEX_PROJECT, config.VERTEX_LOCATION, config.GEMINI_MODEL)

    @property
    def available(self) -> bool:
        return bool(self._key)

    async def json(self, system: str, data: str, schema: Dict, max_tokens: int = 8000) -> Dict:
        """`system` porte les consignes ; `data`, non fiable, n'est jamais mêlé aux consignes."""
        if not self.available:
            raise LLMError("Aucune clé Gemini configurée.")
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": data}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "maxOutputTokens": max_tokens,
                "thinkingConfig": {"thinkingLevel": "LOW"},
            },
        }
        headers = {"x-goog-api-key": self._key}
        try:
            if self._client:
                response = await self._client.post(self._url, json=body, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    response = await client.post(self._url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"Gemini ne répond pas ({type(exc).__name__}).") from exc
        if response.status_code != 200:
            raise LLMError(f"Gemini a répondu HTTP {response.status_code}.")
        try:
            candidate = response.json()["candidates"][0]
            text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
            result = json.loads(text)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("Réponse de Gemini illisible.") from exc
        if not isinstance(result, dict):
            raise LLMError("Réponse de Gemini hors format.")
        return result
