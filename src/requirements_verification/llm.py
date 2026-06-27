from __future__ import annotations

import json
import os
import urllib.request

from .privacy import redact_sensitive_data


class LlmUnavailable(RuntimeError):
    pass


class OpenAICompatibleClient:
    """Minimal OpenAI-compatible chat client for private enterprise endpoints."""

    def __init__(self) -> None:
        self.endpoint = os.getenv("REQV_LLM_ENDPOINT", "").strip()
        self.api_key = os.getenv("REQV_LLM_API_KEY", "").strip()
        self.model = os.getenv("REQV_LLM_MODEL", "").strip()
        if not self.endpoint or not self.api_key or not self.model:
            raise LlmUnavailable("Set REQV_LLM_ENDPOINT, REQV_LLM_API_KEY, and REQV_LLM_MODEL to enable LLM review.")

    def review_requirement(self, requirement_text: str) -> str:
        body = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Review the requirement for ambiguity, testability, privacy, security, and audit readiness. Return concise JSON.",
                },
                {"role": "user", "content": redact_sensitive_data(requirement_text)},
            ],
            "temperature": 0,
        }
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload["choices"][0]["message"]["content"]

