import logging
from typing import Any

import httpx

from src.config.settings import settings


logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self) -> None:
        self._base_url = settings.llm.base_url
        self._model = settings.llm.model
        self._temperature = settings.llm.temperature
        self._timeout = settings.llm.timeout

    async def generate(self, prompt: str, system_prompt: str = "") -> str:
        payload: dict[str, Any] = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self._temperature,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/api/generate",
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        logger.info(
            "LLM response received | model=%s | tokens=%s | duration_ms=%s",
            data.get("model"),
            data.get("eval_count"),
            data.get("total_duration"),
        )
        return data["response"]

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self._base_url}/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False


llm_service = LLMService()
