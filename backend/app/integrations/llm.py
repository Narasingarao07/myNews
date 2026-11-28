"""LLM provider abstraction supporting Google Gemini and OpenAI."""
from __future__ import annotations

import json
import re
from typing import Optional

import httpx

from app.config import get_settings
from app.utils.logging import logger


class LLMClient:
    """Unified async client for Gemini and OpenAI APIs without exposing keys."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def active_provider(self) -> Optional[str]:
        pref = (self.settings.llm_provider or "auto").lower()
        has_gemini = bool(self.settings.gemini_api_key.strip())
        has_openai = bool(self.settings.openai_api_key.strip())

        if pref == "gemini" and has_gemini:
            return "gemini"
        if pref == "openai" and has_openai:
            return "openai"
        if pref == "auto":
            if has_gemini:
                return "gemini"
            if has_openai:
                return "openai"
        return None

    async def generate_json(self, system_prompt: str, user_prompt: str) -> Optional[dict]:
        provider = self.active_provider()
        if not provider:
            return None

        raw_text = await self.generate_text(system_prompt, user_prompt, json_mode=True)
        if not raw_text:
            return None
        return self._extract_json_object(raw_text)

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
    ) -> Optional[str]:
        provider = self.active_provider()
        if provider == "gemini":
            return await self._call_gemini(system_prompt, user_prompt, json_mode=json_mode)
        if provider == "openai":
            return await self._call_openai(system_prompt, user_prompt, json_mode=json_mode)
        return None

    async def _call_gemini(self, system_prompt: str, user_prompt: str, json_mode: bool) -> Optional[str]:
        api_key = self.settings.gemini_api_key.strip()
        primary_model = self.settings.gemini_model.strip() or "gemini-3-flash-preview"
        candidate_models = []
        for m in (primary_model, "gemini-3-flash-preview", "gemini-3.8-flash", "gemini-flash-latest"):
            if m and m not in candidate_models:
                candidate_models.append(m)

        generation_config: dict = {"temperature": 0.2}
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": generation_config,
        }
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            for model in candidate_models:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                try:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code in (404, 429, 503):
                        logger.warning("Gemini model %s returned HTTP %s; trying fallback", model, resp.status_code)
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if not candidates:
                        continue
                    parts = (candidates[0].get("content") or {}).get("parts") or []
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
                except httpx.HTTPStatusError as exc:
                    logger.warning("Gemini API call failed with HTTP %s", exc.response.status_code)
                    return None
                except Exception as exc:
                    logger.warning("Gemini API call failed: %s", type(exc).__name__)
                    return None
        return None

    async def _call_openai(self, system_prompt: str, user_prompt: str, json_mode: bool) -> Optional[str]:
        api_key = self.settings.openai_api_key.strip()
        model = self.settings.openai_model
        url = "https://api.openai.com/v1/chat/completions"
        payload: dict = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices") or []
                if not choices:
                    return None
                return (choices[0].get("message") or {}).get("content", "").strip() or None
        except httpx.HTTPStatusError as exc:
            logger.warning("OpenAI API call failed with HTTP %s", exc.response.status_code)
            return None
        except Exception as exc:
            logger.warning("OpenAI API call failed: %s", type(exc).__name__)
            return None

    @staticmethod
    def _extract_json_object(raw_text: str) -> Optional[dict]:
        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group(0))
                    return parsed if isinstance(parsed, dict) else None
                except Exception:
                    return None
        return None
