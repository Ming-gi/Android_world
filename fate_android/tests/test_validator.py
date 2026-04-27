"""Tests for generated tool static and interface validation."""

from __future__ import annotations

import unittest

from fate_android.schemas import GeneratedToolCandidate, ParameterSpec, ValidationExample
from fate_android.tools.validator import GeneratedToolValidator


class GeneratedToolValidatorTest(unittest.TestCase):

  def setUp(self):
    self.validator = GeneratedToolValidator()

  def test_accepts_safe_delete_tool(self):
    candidate = GeneratedToolCandidate(
        tool_name="delete_text",
        file_name="delete_text.py",
        function_name="delete_text",
        description="Clear text or delete a fixed number of characters.",
        failure_type="delete_operation_failure",
        tool_requirement="Support clear_all and delete_n_chars.",
        parameters={
            "mode": ParameterSpec(type_name="str", required=True),
            "n_chars": ParameterSpec(type_name="int", required=False),
        },
        validation_examples=[
            ValidationExample(
                kwargs={"mode": "clear_all"},
                expected_action_types=["delete"],
            ),
            ValidationExample(
                kwargs={"mode": "delete_n_chars", "n_chars": 3},
                expected_action_types=["delete"],
            ),
        ],
        generated_code="""
def delete_text(ctx, **kwargs):
  mode = kwargs.get("mode", "clear_all")
  if mode == "delete_n_chars":
    count = int(kwargs.get("n_chars", 1))
    target = ctx.first_editable_index()
    action = {"action_type": "delete", "delete_count": count}
    if target is not None:
      action["index"] = target
    return [action]
  target = ctx.first_editable_index()
  action = {"action_type": "delete", "clear_text": True}
  if target is not None:
    action["index"] = target
  return [action]
""".strip(),
    )

    result = self.validator.validate(candidate)
    self.assertTrue(result.accepted)

  def test_rejects_imports_and_os_usage(self):
    candidate = GeneratedToolCandidate(
        tool_name="bad_tool",
        file_name="bad_tool.py",
        function_name="bad_tool",
        description="Invalid tool.",
        failure_type="unknown_failure",
        tool_requirement="None",
        generated_code="""
import os

def bad_tool(ctx, **kwargs):
  os.system("echo nope")
  return []
""".strip(),
    )

    result = self.validator.validate(candidate)
    self.assertFalse(result.accepted)
    self.assertTrue(any("Imports are not allowed" in error for error in result.errors))


if __name__ == "__main__":
  unittest.main()
