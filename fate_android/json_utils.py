"""JSON extraction helpers for LLM responses."""

from __future__ import annotations

import json


def extract_first_json_object(text: str) -> dict:
  """Extracts the first JSON object from a text response."""
  if not text:
    raise ValueError("Empty response.")

  code_fence_marker = "```"
  if code_fence_marker in text:
    segments = text.split(code_fence_marker)
    for segment in segments:
      stripped = segment.strip()
      if stripped.startswith("json"):
        stripped = stripped[4:].strip()
      if stripped.startswith("{") and stripped.endswith("}"):
        return json.loads(stripped)

  start = text.find("{")
  if start < 0:
    raise ValueError("No JSON object found in response.")

  depth = 0
  in_string = False
  escape = False
  for index in range(start, len(text)):
    char = text[index]
    if in_string:
      if escape:
        escape = False
      elif char == "\\":
        escape = True
      elif char == '"':
        in_string = False
      continue
    if char == '"':
      in_string = True
      continue
    if char == "{":
      depth += 1
    elif char == "}":
      depth -= 1
      if depth == 0:
        return json.loads(text[start : index + 1])

  raise ValueError("Unterminated JSON object in response.")
