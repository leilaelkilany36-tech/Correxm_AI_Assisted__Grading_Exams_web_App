"""Shared OpenAI-compatible client for Groq-hosted language models."""

import json
import os
import re
import time
from typing import Any

import requests


class LlmConfigurationError(RuntimeError):
    """Raised when the shared LLM client is missing required configuration."""


class LlmResponseError(RuntimeError):
    """Raised when Groq returns an unusable response."""


def strip_reasoning(content: str) -> str:
    """Remove model reasoning blocks and common Markdown JSON fences."""
    content = re.sub(
        r"<(?:think|thinking)>.*?</(?:think|thinking)>",
        "",
        content,
        flags=re.IGNORECASE | re.DOTALL,
    ).strip()
    content = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE,
    )
    content = re.sub(r"\s*```\s*$", "", content)
    return content.strip()


def parse_json_response(content: str) -> Any:
    """Extract JSON from a Qwen-style answer."""
    cleaned = strip_reasoning(content)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}|\[.*\]", cleaned, flags=re.DOTALL)
        if not match:
            raise LlmResponseError("The LLM response did not contain valid JSON")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as error:
            raise LlmResponseError(
                "The LLM response did not contain valid JSON"
            ) from error


class GroqLlmClient:
    """Small reusable client for Groq/OpenAI-compatible chat completions."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 3,
        timeout: float = 120,
        sleep=time.sleep,
    ) -> None:
        self.base_url = (
            base_url
            or os.getenv("LLM_BASE_URL")
            or "https://api.groq.com/openai/v1"
        ).rstrip("/")
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY")
        self.model = (
            model
            or os.getenv("LLM_MODEL")
            or os.getenv("GROQ_MODEL")
            or "qwen/qwen3-32b"
        )
        self.max_retries = max_retries
        self.timeout = timeout
        self._sleep = sleep

        if not self.api_key:
            raise LlmConfigurationError(
                "LLM_API_KEY or GROQ_API_KEY is not configured"
            )

    @property
    def chat_url(self) -> str:
        return f"{self.base_url}/chat/completions"

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0,
        response_format: dict[str, str] | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if response_format:
            payload["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        for attempt in range(self.max_retries + 1):
            response = requests.post(
                self.chat_url,
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            if response.status_code == 429:
                if attempt >= self.max_retries:
                    raise LlmResponseError(
                        f"Groq quota exceeded after {self.max_retries + 1} attempts"
                    )
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = float(retry_after) if retry_after is not None else 2 ** attempt
                except ValueError:
                    delay = 2 ** attempt
                self._sleep(delay)
                continue
            if response.status_code >= 400:
                raise LlmResponseError(
                    f"LLM API returned HTTP {response.status_code}: "
                    f"{response.text}"
                )

            try:
                content = response.json()["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
                raise LlmResponseError("Invalid chat completion response") from error
            if not isinstance(content, str):
                raise LlmResponseError("The chat completion content must be text")
            return strip_reasoning(content)
        raise LlmResponseError("The LLM request failed")

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0,
    ) -> Any:
        content = self.chat(
            messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return parse_json_response(content)

    def structure_json(
        self,
        text: str,
        schema: dict[str, Any],
        *,
        instructions: str = "Structure the text exactly according to the JSON schema.",
    ) -> Any:
        prompt = (
            f"{instructions}\n\n"
            "Return only a valid JSON object matching this JSON schema:\n"
            f"{json.dumps(schema, ensure_ascii=False)}\n\n"
            "Text to structure:\n"
            f"{text}"
        )
        return self.chat_json(
            [{"role": "user", "content": prompt}],
            temperature=0,
        )
