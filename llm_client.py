from __future__ import annotations

import json
import urllib.error
import urllib.request

from config import settings


class LLMClient:
    """OpenAI-compatible chat client using the standard library only."""

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 base_url: str | None = None, timeout: float = 20) -> None:
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.model = model if model is not None else settings.llm_model
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.model)

    def chat(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.1,
             max_tokens: int = 512) -> str:
        if not self.enabled:
            raise RuntimeError("LLM is not configured; set ANSWER_MODE=llm, LLM_API_KEY and LLM_MODEL")
        request_body = json.dumps({
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=request_body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return str(payload["choices"][0]["message"]["content"]).strip()
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc


def mock_chat(system_prompt: str, user_prompt: str) -> str:
    """Backwards-compatible offline response helper."""
    if "（无）" in user_prompt:
        return "没有可靠的本地检索资料，无法回答这个问题，不进行猜测。"
    return "根据本地检索资料，以下结论仅基于所列证据。"
