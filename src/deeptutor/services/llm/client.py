"""Minimal OpenAI-compatible chat completion client."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class LLMConfigurationError(RuntimeError):
    pass


class LLMClient:
    def __init__(self) -> None:
        self.base_url = os.environ.get("STUDYHACK_LLM_BASE_URL", "").strip().rstrip("/")
        self.api_key = os.environ.get("STUDYHACK_LLM_API_KEY", "").strip()
        self.model = os.environ.get("STUDYHACK_LLM_MODEL", "").strip()
        missing = [
            name
            for name, value in (
                ("STUDYHACK_LLM_BASE_URL", self.base_url),
                ("STUDYHACK_LLM_API_KEY", self.api_key),
                ("STUDYHACK_LLM_MODEL", self.model),
            )
            if not value
        ]
        if missing:
            raise LLMConfigurationError("missing " + ", ".join(missing))

    def complete_sync(self, prompt: str, system_prompt: str) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "stream": False,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:600]
            raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM connection failed: {exc.reason}") from exc
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("LLM response has no choices")
        content = choices[0].get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("LLM response has no text content")
        return content


def get_llm_client() -> LLMClient:
    return LLMClient()
