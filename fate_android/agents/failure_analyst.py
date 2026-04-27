"""LLM-based failure analyst that converts failed traces into tool requirements."""

from __future__ import annotations

import json

from fate_android.json_utils import extract_first_json_object
from fate_android.llm import TextLlm
from fate_android.schemas import FailureDiagnosis, FailureSample


FAILURE_ANALYST_PROMPT = """You analyze failed AndroidWorld trajectories.

Given a structured failure sample, produce a compact JSON diagnosis with exactly
these keys:
- failure_type
- symptom
- root_cause
- tool_needed
- tool_requirement
- confidence
- evidence_steps

Constraints:
- failure_type must be short and reusable, e.g. delete_operation_failure,
  open_app_navigation_failure, adaptive_swipe_failure, text_edit_failure,
  ui_grounding_failure, env_context_missing, unknown_failure.
- tool_needed should be a short tool name, e.g. DeleteText, AdaptiveSwipe,
  OpenAppFast.
- tool_requirement must state the minimum missing capability.
- evidence_steps must be a list of step numbers.
- Output JSON only.

Failure sample:
{sample_json}
"""


class FailureAnalystAgent:
  """Prompt-driven failure analyst."""

  def __init__(self, llm: TextLlm):
    self.llm = llm

  def analyze(self, sample: FailureSample) -> FailureDiagnosis:
    prompt = FAILURE_ANALYST_PROMPT.format(
        sample_json=json.dumps(sample.to_dict(), ensure_ascii=True, default=str)
    )
    response_text, _, _ = self.llm.predict(prompt)
    payload = extract_first_json_object(response_text)
    return FailureDiagnosis(
        failure_type=str(payload["failure_type"]),
        symptom=str(payload["symptom"]),
        root_cause=str(payload["root_cause"]),
        tool_needed=str(payload["tool_needed"]),
        tool_requirement=str(payload["tool_requirement"]),
        confidence=float(payload.get("confidence", 0.0)),
        evidence_steps=[int(step) for step in payload.get("evidence_steps", [])],
    )
