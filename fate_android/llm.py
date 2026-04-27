"""LLM protocol and deterministic replay wrapper for testing."""

from __future__ import annotations

from collections import deque
import os
import time
from typing import Any, Optional, Protocol

from openai import OpenAI


class TextLlm(Protocol):
  """Text-only LLM protocol compatible with android_world.agents.infer wrappers."""

  def predict(self, text_prompt: str) -> tuple[str, Optional[bool], Any]:
    ...


class ReplayTextLlm:
  """Deterministic LLM stub that replays queued responses."""

  def __init__(self, responses: list[str]):
    self._responses = deque(responses)
    self.prompts: list[str] = []

  def predict(self, text_prompt: str) -> tuple[str, Optional[bool], Any]:
    self.prompts.append(text_prompt)
    if not self._responses:
      raise RuntimeError("ReplayTextLlm has no remaining responses.")
    return self._responses.popleft(), True, None


class QwenTextLlm:
  """Standalone Qwen text wrapper for tool synthesis without infer.py imports."""

  RETRY_WAITING_SECONDS = 5

  def __init__(
      self,
      model_name: str = "qwen-turbo",
      api_key: str | None = None,
      temperature: float = 0.0,
      max_retry: int = 3,
      base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
  ):
    resolved_api_key = api_key or os.environ.get("QWEN_API_KEY")
    if not resolved_api_key:
      raise RuntimeError(
          "QWEN_API_KEY is not set. Provide api_key or set the environment variable."
      )
    self.client = OpenAI(api_key=resolved_api_key, base_url=base_url)
    self.model_name = model_name
    self.temperature = temperature
    self.max_retry = max(1, min(int(max_retry), 5))

  def predict(self, text_prompt: str) -> tuple[str, Optional[bool], Any]:
    wait_seconds = self.RETRY_WAITING_SECONDS
    remaining = self.max_retry
    last_error: Exception | None = None
    while remaining > 0:
      try:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": text_prompt}],
            temperature=self.temperature,
            max_tokens=2000,
            stream=False,
        )
        content = response.choices[0].message.content
        return content or "", True, response
      except Exception as exc:  # pylint: disable=broad-exception-caught
        last_error = exc
        remaining -= 1
        if remaining <= 0:
          break
        time.sleep(wait_seconds)
        wait_seconds *= 2
    raise RuntimeError(f"QwenTextLlm request failed: {last_error}")
