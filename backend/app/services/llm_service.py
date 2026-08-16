import json
import time
from typing import Dict, Any, Type, Optional, Tuple
from loguru import logger
from pydantic import BaseModel
from openai import OpenAI

from app.core.config import settings


class LLMService:
    """
    Centralized, provider-replaceable LLM service.
    Supports structured JSON generation, text completion, token usage tracking,
    and automatic retries for transient failures.
    """

    def __init__(self):
        self._client: Optional[OpenAI] = None

    def _get_client(self) -> OpenAI:
        if self._client is None:
            kwargs = {}
            if settings.OPENAI_API_KEY:
                kwargs["api_key"] = settings.OPENAI_API_KEY
            if settings.LLM_BASE_URL:
                kwargs["base_url"] = settings.LLM_BASE_URL

            self._client = OpenAI(**kwargs)
        return self._client

    def generate_response(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.1,
    ) -> Tuple[str, Dict[str, int]]:
        """
        Generate plain text LLM response.

        Returns:
            (response_text, token_usage_dict)
        """
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        last_error = None
        max_retries = 2

        for attempt in range(max_retries + 1):
            try:
                response = client.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )

                content = response.choices[0].message.content or ""
                usage = {
                    "prompt_tokens": getattr(response.usage, "prompt_tokens", 0) if response.usage else 0,
                    "completion_tokens": getattr(response.usage, "completion_tokens", 0) if response.usage else 0,
                    "total_tokens": getattr(response.usage, "total_tokens", 0) if response.usage else 0,
                }
                return content, usage

            except Exception as e:
                last_error = e
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    time.sleep(1.0 * (attempt + 1))

        raise RuntimeError(f"LLM generation failed after {max_retries + 1} attempts: {last_error}")

    def generate_structured(
        self,
        prompt: str,
        response_model: Type[BaseModel],
        system_prompt: Optional[str] = None,
        max_tokens: int = 2500,
        temperature: float = 0.0,
    ) -> Tuple[BaseModel, Dict[str, int]]:
        """
        Generate structured Pydantic object from LLM response.

        Returns:
            (parsed_pydantic_instance, token_usage_dict)
        """
        client = self._get_client()

        json_schema_prompt = (
            f"\n\nYou MUST respond ONLY with a valid JSON object matching the following JSON Schema:\n"
            f"{json.dumps(response_model.model_json_schema(), indent=2)}\n"
            f"Do NOT include markdown formatting or extra text outside the JSON."
        )

        full_system_prompt = (system_prompt or "") + json_schema_prompt

        messages = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": prompt},
        ]

        last_error = None
        max_retries = 2

        for attempt in range(max_retries + 1):
            try:
                response = client.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    response_format={"type": "json_object"} if hasattr(client.chat.completions, "create") else None,
                )

                content = response.choices[0].message.content or ""
                # Strip markdown fence if present
                cleaned_content = content.strip()
                if cleaned_content.startswith("```json"):
                    cleaned_content = cleaned_content[7:]
                if cleaned_content.startswith("```"):
                    cleaned_content = cleaned_content[3:]
                if cleaned_content.endswith("```"):
                    cleaned_content = cleaned_content[:-3]
                cleaned_content = cleaned_content.strip()

                parsed_data = response_model.model_validate_json(cleaned_content)
                usage = {
                    "prompt_tokens": getattr(response.usage, "prompt_tokens", 0) if response.usage else 0,
                    "completion_tokens": getattr(response.usage, "completion_tokens", 0) if response.usage else 0,
                    "total_tokens": getattr(response.usage, "total_tokens", 0) if response.usage else 0,
                }
                return parsed_data, usage

            except Exception as e:
                last_error = e
                logger.warning(f"LLM structured call attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    time.sleep(1.0 * (attempt + 1))

        raise RuntimeError(f"LLM structured generation failed after {max_retries + 1} attempts: {last_error}")


# Singleton instance
llm_service = LLMService()
