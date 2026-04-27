"""Tests for failure collection from AndroidWorld checkpoint episodes."""

from __future__ import annotations

import unittest
import os
import shutil
import uuid

from android_world import checkpointer
from android_world import constants

from fate_android.failure_collector import FailureCollector


class FailureCollectorTest(unittest.TestCase):

  def _make_workspace(self) -> str:
    base_dir = os.path.join(os.getcwd(), "output")
    os.makedirs(base_dir, exist_ok=True)
    workspace = os.path.join(base_dir, f"fate_android_test_{uuid.uuid4().hex}")
    os.makedirs(workspace, exist_ok=False)
    return workspace

  def test_collects_failed_episode_from_checkpoint(self):
    episode = {
        constants.EpisodeConstants.GOAL: "Rename the note to shopping_list.",
        constants.EpisodeConstants.TASK_TEMPLATE: "MarkorRenameNote",
        constants.EpisodeConstants.INSTANCE_ID: 0,
        constants.EpisodeConstants.IS_SUCCESSFUL: 0.0,
        constants.EpisodeConstants.EPISODE_LENGTH: 3,
        constants.EpisodeConstants.EXCEPTION_INFO: None,
        constants.EpisodeConstants.EPISODE_DATA: {
            "step_number": [0, 1, 2],
            "action_output": [
                '{"action_type": "click", "index": 1}',
                '{"action_type": "input_text", "index": 2, "text": "shopping_list"}',
                '{"action_type": "input_text", "index": 2, "text": "shopping_list"}',
            ],
            "action_output_json": [None, None, None],
            "action_reason": [
                "Open rename dialog.",
                "Type new name.",
                "Retry typing new name.",
            ],
            "summary": [
                "Opened rename dialog.",
                "Typed into field but original text remained.",
                "Retried input and still failed.",
            ],
            "before_ui_elements": [[], [], []],
        },
    }

    tmpdir = self._make_workspace()
    try:
      cp = checkpointer.IncrementalCheckpointer(tmpdir)
      cp.save_episodes([episode], "markor_0")

      collector = FailureCollector()
      samples = collector.collect_from_checkpoint_dir(tmpdir)
    finally:
      shutil.rmtree(tmpdir, ignore_errors=True)

    self.assertEqual(len(samples), 1)
    sample = samples[0]
    self.assertEqual(sample.task_id, "MarkorRenameNote_0")
    self.assertEqual(sample.final_status, "failed_max_steps")
    self.assertEqual(sample.episode_length, 3)
    self.assertIn("Retried input", sample.failure_summary)
    self.assertEqual(len(sample.action_history), 3)


if __name__ == "__main__":
  unittest.main()
