"""Runtime loader and executor for validated generated tools."""

from __future__ import annotations

from typing import Any

from android_world.env import json_action

from fate_android.schemas import ToolRegistryEntry
from fate_android.tools.registry import ToolRegistry
from fate_android.tools.schema import ToolContext
from fate_android.tools.validator import GeneratedToolValidator


class ToolRuntime:
  """Loads validated generated tools and executes them via JSONAction."""

  def __init__(
      self,
      registry: ToolRegistry,
      validator: GeneratedToolValidator | None = None,
  ):
    self.registry = registry
    self.validator = validator or GeneratedToolValidator()

  def call_tool(
      self, tool_name: str, ctx: ToolContext, **kwargs: Any
  ) -> list[json_action.JSONAction]:
    entry = self._require_entry(tool_name)
    tool_fn = self._load_tool(entry)
    raw_actions = tool_fn(ctx, **kwargs)
    if not isinstance(raw_actions, list):
      raise TypeError("Generated tool must return a list of action dictionaries.")
    return [json_action.JSONAction(**action) for action in raw_actions]

  def execute_tool(
      self, tool_name: str, ctx: ToolContext, env: Any, **kwargs: Any
  ) -> list[json_action.JSONAction]:
    actions = self.call_tool(tool_name, ctx, **kwargs)
    for action in actions:
      env.execute_action(action)
    return actions

  def _require_entry(self, tool_name: str) -> ToolRegistryEntry:
    entry = self.registry.get(tool_name)
    if entry is None:
      raise KeyError(f"Unknown tool: {tool_name}")
    return entry

  def _load_tool(self, entry: ToolRegistryEntry) -> Any:
    with open(entry.file, "r", encoding="utf-8") as handle:
      code = handle.read()
    return self.validator.load_tool_function(code, entry.function)
