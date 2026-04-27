"""LLM-based constrained code generator for Android tool functions."""

from __future__ import annotations

import json
import re

from fate_android.json_utils import extract_first_json_object
from fate_android.llm import TextLlm
from fate_android.schemas import (
    FailureDiagnosis,
    FailureSample,
    GeneratedToolCandidate,
)


TOOL_BUILDER_PROMPT = """You generate a small Android tool function for AndroidWorld.

Target execution interface:
- The generated function must have signature:
  def <function_name>(ctx, **kwargs):
      ...
      return [{{"action_type": ...}}, ...]

Hard constraints:
- Return a list of JSONAction-compatible dictionaries only.
- Do not import anything.
- Do not read or write files.
- Do not call os.system, subprocess, requests, socket, eval, exec, open,
  compile, __import__, globals, locals, vars, getattr, setattr, delattr.
- Use only existing AndroidWorld action types and fields.
- Prefer existing action types: click, input_text, delete, scroll, swipe,
  drag_and_drop, draw, open_app, navigate_back, navigate_home, wait,
  keyboard_enter, press_keyboard.
- The function may use these context helpers if needed:
  ctx.goal
  ctx.current_app
  ctx.ui_elements
  ctx.first_editable_index()
  ctx.first_scrollable_index()
  ctx.editable_indices()
  ctx.scrollable_indices()
  ctx.find_first_text(substring)

JSON output schema:
{{
  "tool_name": "...",
  "file_name": "...",
  "function_name": "...",
  "description": "...",
  "parameters": {{
    "param_name": {{
      "type_name": "str|int|bool",
      "required": true,
      "description": "...",
      "default": null,
      "enum": ["optional", "values"]
    }}
  }},
  "validation_examples": [
    {{
      "kwargs": {{"example": "value"}},
      "expected_action_types": ["delete"]
    }}
  ],
  "generated_code": "def ..."
}}

Failure sample:
{sample_json}

Failure diagnosis:
{diagnosis_json}

Output JSON only.
"""


class ToolBuilderAgent:
  """Prompt-driven tool code generator."""

  def __init__(self, llm: TextLlm):
    self.llm = llm

  def build(
      self, sample: FailureSample, diagnosis: FailureDiagnosis
  ) -> GeneratedToolCandidate:
    prompt = TOOL_BUILDER_PROMPT.format(
        sample_json=json.dumps(sample.to_dict(), ensure_ascii=True, default=str),
        diagnosis_json=json.dumps(
            diagnosis.to_dict(), ensure_ascii=True, default=str
        ),
    )
    response_text, _, _ = self.llm.predict(prompt)
    payload = extract_first_json_object(response_text)
    candidate = GeneratedToolCandidate.from_dict(
        payload | {
            "failure_type": diagnosis.failure_type,
            "tool_requirement": diagnosis.tool_requirement,
        }
    )
    candidate.tool_name = self._slugify(candidate.tool_name or diagnosis.tool_needed)
    candidate.function_name = self._slugify(candidate.function_name or candidate.tool_name)
    if not candidate.file_name:
      candidate.file_name = f"{candidate.function_name}.py"
    elif not candidate.file_name.endswith(".py"):
      candidate.file_name = f"{candidate.file_name}.py"
    return candidate

  def _slugify(self, value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip())
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug.lower() or "generated_tool"
