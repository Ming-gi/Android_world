"""Registry persistence for validated generated tools."""

from __future__ import annotations

import json
import os

from fate_android.schemas import GeneratedToolCandidate, ToolRegistryEntry


class ToolRegistry:
  """Stores and persists validated tools."""

  def __init__(self, registry_path: str):
    self.registry_path = registry_path
    self._entries: dict[str, ToolRegistryEntry] = {}
    if os.path.isfile(registry_path):
      self.load()

  def load(self) -> dict[str, ToolRegistryEntry]:
    with open(self.registry_path, "r", encoding="utf-8") as handle:
      payload = json.load(handle)
    self._entries = {
        str(name): ToolRegistryEntry.from_dict(entry)
        for name, entry in dict(payload).items()
    }
    return dict(self._entries)

  def save(self) -> None:
    os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
    with open(self.registry_path, "w", encoding="utf-8") as handle:
      json.dump(
          {
              name: entry.to_dict()
              for name, entry in sorted(self._entries.items())
          },
          handle,
          ensure_ascii=True,
          indent=2,
          sort_keys=True,
      )

  def register(self, candidate: GeneratedToolCandidate, file_path: str) -> ToolRegistryEntry:
    entry = ToolRegistryEntry(
        tool_name=candidate.tool_name,
        file=file_path,
        function=candidate.function_name,
        description=candidate.description,
        parameters=candidate.parameters,
        failure_type=candidate.failure_type,
        tool_requirement=candidate.tool_requirement,
        status="validated",
    )
    self._entries[entry.tool_name] = entry
    self.save()
    return entry

  def get(self, tool_name: str) -> ToolRegistryEntry | None:
    return self._entries.get(tool_name)

  def list_entries(self) -> list[ToolRegistryEntry]:
    return list(self._entries.values())
