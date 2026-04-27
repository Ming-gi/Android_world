"""Runtime context passed into generated tools."""

from __future__ import annotations

import dataclasses
from typing import Any


@dataclasses.dataclass(slots=True)
class ToolContext:
  """Safe runtime context exposed to generated tool functions."""

  goal: str
  ui_elements: list[Any] = dataclasses.field(default_factory=list)
  current_app: str | None = None
  screen_size: tuple[int, int] | None = None
  extra: dict[str, Any] = dataclasses.field(default_factory=dict)

  def editable_indices(self) -> list[int]:
    return [
        index
        for index, element in enumerate(self.ui_elements)
        if getattr(element, "is_editable", False)
    ]

  def first_editable_index(self) -> int | None:
    indices = self.editable_indices()
    return indices[0] if indices else None

  def scrollable_indices(self) -> list[int]:
    return [
        index
        for index, element in enumerate(self.ui_elements)
        if getattr(element, "is_scrollable", False)
    ]

  def first_scrollable_index(self) -> int | None:
    indices = self.scrollable_indices()
    return indices[0] if indices else None

  def find_first_text(self, substring: str) -> int | None:
    needle = substring.strip().lower()
    if not needle:
      return None
    for index, element in enumerate(self.ui_elements):
      text_blob = " ".join(
          filter(
              None,
              [
                  getattr(element, "text", None),
                  getattr(element, "content_description", None),
                  getattr(element, "resource_id", None),
              ],
          )
      ).lower()
      if needle in text_blob:
        return index
    return None
