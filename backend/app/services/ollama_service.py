"""
OllamaService — async client for the Ollama REST API.

Wraps POST /api/chat for two use-cases:
  - analyse()         : extract structured JSON from a call transcript
  - generate_followup(): produce a natural follow-up question for missing fields
"""
from __future__ import annotations

import httpx
from jinja2 import Template

from app.ai.prompts import (
    DISPATCH_FORBIDDEN_INSTRUCTION,
    EXTRACTION_PROMPT_TEMPLATE,
    FOLLOWUP_PROMPT_TEMPLATE,
)
from app.core.config import settings
from app.core.exceptions import OllamaUnavailableError


class OllamaService:
    """Async wrapper around the Ollama /api/chat endpoint."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def analyse(self, transcript: str) -> str:
        """Send the transcript to Ollama and return the raw JSON string.

        The extraction prompt is rendered with the transcript and the
        dispatch-forbidden safety instruction.  The request uses
        ``format="json"`` to ask Ollama to constrain its output to valid
        JSON and a 120-second timeout to accommodate larger models.

        Raises:
            OllamaUnavailableError: when the Ollama server cannot be
                reached or the connection times out.
        """
        rendered = Template(EXTRACTION_PROMPT_TEMPLATE).render(
            transcript=transcript,
            dispatch_forbidden=DISPATCH_FORBIDDEN_INSTRUCTION,
        )

        payload = {
            "model": settings.OLLAMA_MODEL,
            "messages": [{"role": "user", "content": rendered}],
            "format": "json",
            "stream": False,
        }

        return await self._post(payload, timeout=120.0)

    async def generate_followup(self, missing: list[str]) -> str:
        """Generate a natural follow-up question for the listed missing fields.

        Raises:
            OllamaUnavailableError: when the Ollama server cannot be
                reached or the connection times out.
        """
        rendered = Template(FOLLOWUP_PROMPT_TEMPLATE).render(missing_fields=missing)

        payload = {
            "model": settings.OLLAMA_MODEL,
            "messages": [{"role": "user", "content": rendered}],
            "stream": False,
        }

        return await self._post(payload, timeout=120.0)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _post(self, payload: dict, *, timeout: float) -> str:
        """POST *payload* to ``{OLLAMA_BASE_URL}/api/chat`` and return the
        ``message.content`` string from the response.

        Connection and timeout errors are re-raised as
        :class:`OllamaUnavailableError`.
        """
        url = f"{settings.OLLAMA_BASE_URL}/api/chat"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
        except httpx.ConnectError as exc:
            raise OllamaUnavailableError(
                "Ollama server is unreachable",
                detail=str(exc),
            ) from exc
        except httpx.TimeoutException as exc:
            raise OllamaUnavailableError(
                "Ollama request timed out",
                detail=str(exc),
            ) from exc

        return response.json()["message"]["content"]


# Module-level singleton — import and use directly in routes/services.
ollama_service = OllamaService()
