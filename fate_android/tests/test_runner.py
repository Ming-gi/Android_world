"""Tests for end-to-end tool synthesis, registration, and runtime execution."""

from __future__ import annotations

import os
import shutil
import unittest
import uuid

from android_world.env import json_action

from fate_android.failure_collector import FailureCollector
from fate_android.llm import ReplayTextLlm
from fate_android.runner import FateAndroidPipeline
from fate_android.schemas import FailureSample
from fate_android.tools.runtime import ToolContext, ToolRuntime


class _FakeEnv:
  def __init__(self):
    self.actions = []

  def execute_action(self, action: json_action.JSONAction):
    self.actions.append(action)


class FateAndroidPipelineTest(unittest.TestCase):

  def _make_workspace(self) -> str:
    base_dir = os.path.join(os.getcwd(), "output")
    os.makedirs(base_dir, exist_ok=True)
    workspace = os.path.join(base_dir, f"fate_android_test_{uuid.uuid4().hex}")
    os.makedirs(workspace, exist_ok=False)
    return workspace

  def build_sample(self) -> FailureSample:
    return FailureSample(
        task_id="MarkorRenameNote_0",
        task_template="MarkorRenameNote",
        instruction="Rename the note to shopping_list.",
        final_status="failed_max_steps",
        failure_summary="Typed into field but original text remained.",
        action_history=[
            {
                "step_number": 1,
                "action_output": '{"action_type":"input_text","index":1,"text":"shopping_list"}',
                "action_reason": "Type the new title.",
                "summary": "Typed into field but original text remained.",
            }
        ],
        ui_history=[{"step_number": 1, "n_ui_elements": 4, "n_editable": 1, "n_scrollable": 0}],
        episode_length=5,
    )

  def test_pipeline_writes_and_executes_validated_tool(self):
    diagnosis_response = """
{
  "failure_type": "delete_operation_failure",
  "symptom": "The agent repeatedly typed into a text field without clearing the old text.",
  "root_cause": "The text field required a stronger deletion action before typing.",
  "tool_needed": "DeleteText",
  "tool_requirement": "Support clear_all and delete_n_chars.",
  "confidence": 0.94,
  "evidence_steps": [1]
}
""".strip()
    builder_response = """
{
  "tool_name": "delete_text",
  "file_name": "delete_text.py",
  "function_name": "delete_text",
  "description": "Clear a text field or delete a fixed number of trailing characters.",
  "parameters": {
    "mode": {
      "type_name": "str",
      "required": true,
      "description": "clear_all or delete_n_chars",
      "enum": ["clear_all", "delete_n_chars"]
    },
    "n_chars": {
      "type_name": "int",
      "required": false,
      "description": "Number of characters to delete when mode is delete_n_chars."
    }
  },
  "validation_examples": [
    {
      "kwargs": {"mode": "clear_all"},
      "expected_action_types": ["delete"]
    }
  ],
  "generated_code": "def delete_text(ctx, **kwargs):\\n  mode = kwargs.get(\\"mode\\", \\"clear_all\\")\\n  target = ctx.first_editable_index()\\n  action = {\\"action_type\\": \\"delete\\"}\\n  if target is not None:\\n    action[\\"index\\"] = target\\n  if mode == \\"delete_n_chars\\":\\n    action[\\"delete_count\\"] = int(kwargs.get(\\"n_chars\\", 1))\\n  else:\\n    action[\\"clear_text\\"] = True\\n  return [action]"
}
""".strip()

    llm = ReplayTextLlm([diagnosis_response, builder_response])
    tmpdir = self._make_workspace()
    try:
      pipeline = FateAndroidPipeline(llm=llm, workspace_dir=tmpdir)
      result = pipeline.synthesize_from_failure(self.build_sample())

      self.assertTrue(result.audit_result.accepted)
      self.assertIsNotNone(result.registry_entry)
      self.assertTrue(os.path.isfile(result.written_file))

      runtime = ToolRuntime(pipeline.registry, pipeline.validator)
      ctx = ToolContext(goal=self.build_sample().instruction)
      env = _FakeEnv()
      actions = runtime.execute_tool("delete_text", ctx, env, mode="clear_all")

      self.assertEqual(len(actions), 1)
      self.assertEqual(actions[0].action_type, "delete")
      self.assertTrue(actions[0].clear_text)
      self.assertEqual(len(env.actions), 1)
    finally:
      shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
  unittest.main()
