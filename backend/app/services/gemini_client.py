import asyncio
import json
import re
from typing import Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)


class GeminiClientError(Exception):
    pass


class GeminiClient:
    """Thin async wrapper around the official google-genai SDK with structured JSON output."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self._client: Optional[genai.Client] = None

    def is_configured(self) -> bool:
        key = (self.settings.gemini_api_key or "").strip()
        return bool(key) and key != "your_gemini_api_key_here"

    def _get_client(self) -> genai.Client:
        if not self.is_configured():
            raise GeminiClientError(
                "GEMINI_API_KEY is not configured. Add a valid Gemini API key to backend/.env."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.gemini_api_key.strip())
        return self._client

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_model: Type[T],
        temperature: float = 0.2,
        max_retries: int = 2,
    ) -> T:
        client = self._get_client()
        last_error: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                result = await asyncio.to_thread(
                    self._call_sync,
                    client,
                    system_instruction,
                    prompt,
                    response_model,
                    temperature,
                )
                return result
            except Exception as exc:
                last_error = exc
                if attempt < max_retries:
                    await asyncio.sleep(1.5 * (attempt + 1))

        raise GeminiClientError(
            f"Gemini API request failed after {max_retries + 1} attempts: {last_error}"
        )

    def _call_sync(
        self,
        client: genai.Client,
        system_instruction: str,
        prompt: str,
        response_model: Type[T],
        temperature: float,
    ) -> T:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=response_model,
            temperature=temperature,
        )
        response = client.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=config,
        )

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_model):
            return parsed

        raw_text = (response.text or "").strip()
        if not raw_text:
            raise GeminiClientError("Gemini returned an empty response.")

        cleaned = self._strip_code_fences(raw_text)
        try:
            return response_model.model_validate_json(cleaned)
        except Exception:
            data = json.loads(cleaned)
            return response_model.model_validate(data)

    @staticmethod
    def _strip_code_fences(text: str) -> str:
        fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
        return fenced.group(1).strip() if fenced else text
