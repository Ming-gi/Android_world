"""Failure collection from AndroidWorld checkpoint episodes."""

from __future__ import annotations

import os
from typing import Any

from android_world import checkpointer
from android_world import constants
from android_world.env import json_action

from fate_android.schemas import FailureSample


class FailureCollector:
  """Collects structured failed samples from checkpoint directories."""

  def __init__(self, tail_steps: int = 6):
    self.tail_steps = max(1, tail_steps)

  def collect_from_checkpoint_dir(
      self, checkpoint_dir: str, include_success: bool = False
  ) -> list[FailureSample]:
    loader = checkpointer.IncrementalCheckpointer(checkpoint_dir)
    episodes = loader.load()
    samples = []
    for episode in episodes:
      if not include_success and episode.get(constants.EpisodeConstants.IS_SUCCESSFUL):
        continue
      samples.append(self.sample_from_episode(episode, checkpoint_dir))
    return samples

  def sample_from_episode(
      self, episode: dict[str, Any], source_path: str | None = None
  ) -> FailureSample:
    episode_data = dict(episode.get(constants.EpisodeConstants.EPISODE_DATA, {}))
    step_records = _transpose_dol_to_lod(episode_data) if episode_data else []
    tail_records = step_records[-self.tail_steps :]
    action_history = [self._step_to_action_record(step) for step in tail_records]
    ui_history = [self._step_to_ui_record(step) for step in tail_records]
    failure_summary = self._derive_failure_summary(tail_records)
    task_template = str(episode.get(constants.EpisodeConstants.TASK_TEMPLATE, ""))
    instance_id = episode.get(constants.EpisodeConstants.INSTANCE_ID, 0)
    task_id = f"{task_template}_{instance_id}"

    return FailureSample(
        task_id=task_id,
        task_template=task_template,
        instruction=str(episode.get(constants.EpisodeConstants.GOAL, "")),
        final_status=self._derive_final_status(episode),
        failure_summary=failure_summary,
        action_history=action_history,
        ui_history=ui_history,
        episode_length=int(episode.get(constants.EpisodeConstants.EPISODE_LENGTH, len(step_records) or 0)),
        source_path=source_path,
        raw_episode=episode,
    )

  def _derive_final_status(self, episode: dict[str, Any]) -> str:
    if episode.get(constants.EpisodeConstants.EXCEPTION_INFO) is not None:
      return "failed_exception"
    if episode.get(constants.EpisodeConstants.IS_SUCCESSFUL):
      return "success"
    return "failed_max_steps"

  def _step_to_action_record(self, step: dict[str, Any]) -> dict[str, Any]:
    action_json = step.get("action_output_json")
    if isinstance(action_json, json_action.JSONAction):
      normalized_action = action_json.as_dict(skip_none=True)
    elif hasattr(action_json, "as_dict"):
      normalized_action = action_json.as_dict(skip_none=True)
    else:
      normalized_action = action_json
    return {
        "step_number": step.get(constants.STEP_NUMBER),
        "action": normalized_action,
        "action_output": step.get("action_output"),
        "action_reason": step.get("action_reason"),
        "summary": step.get("summary"),
    }

  def _step_to_ui_record(self, step: dict[str, Any]) -> dict[str, Any]:
    ui_elements = step.get("before_ui_elements") or []
    return {
        "step_number": step.get(constants.STEP_NUMBER),
        "n_ui_elements": len(ui_elements),
        "n_editable": sum(1 for element in ui_elements if getattr(element, "is_editable", False)),
        "n_scrollable": sum(1 for element in ui_elements if getattr(element, "is_scrollable", False)),
    }

  def _derive_failure_summary(self, tail_records: list[dict[str, Any]]) -> str:
    for step in reversed(tail_records):
      summary = step.get("summary")
      if summary:
        return str(summary)
    if tail_records:
      return "Failed episode with no explicit summary; inspect action history."
    return "Failed episode with no recorded step data."


def _transpose_dol_to_lod(data: dict[str, list[Any]]) -> list[dict[str, Any]]:
  """Local copy of episode_runner.transpose_dol_to_lod without extra deps."""
  if not data:
    return []
  keys = list(data.keys())
  rows = zip(*data.values())
  return [dict(zip(keys, values)) for values in rows]
