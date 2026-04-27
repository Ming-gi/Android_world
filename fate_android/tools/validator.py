"""Static and interface validation for generated tool functions."""

from __future__ import annotations

import ast
from typing import Any

from android_world.env import json_action
from android_world.env import representation_utils

from fate_android.schemas import GeneratedToolCandidate, ToolAuditResult
from fate_android.tools.schema import ToolContext


_DANGEROUS_CALL_NAMES = frozenset(
    {
        "open",
        "exec",
        "eval",
        "compile",
        "__import__",
        "input",
        "globals",
        "locals",
        "vars",
        "getattr",
        "setattr",
        "delattr",
    }
)

_DANGEROUS_ROOT_NAMES = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "pathlib",
        "shutil",
        "socket",
        "requests",
        "httpx",
        "pickle",
        "gzip",
    }
)

_SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "range": range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}


class GeneratedToolValidator:
  """Validates generated code before tool registration."""

  def validate(self, candidate: GeneratedToolCandidate) -> ToolAuditResult:
    errors: list[str] = []
    warnings: list[str] = []

    static_ok = self._validate_static(candidate, errors)
    interface_ok = False
    action_ok = False
    if static_ok:
      try:
        tool_fn = self._load_tool_function(
            candidate.generated_code, candidate.function_name
        )
      except Exception as exc:  # pylint: disable=broad-exception-caught
        errors.append(f"Failed to load generated tool: {exc}")
      else:
        interface_ok, action_ok = self._validate_interface(
            candidate, tool_fn, errors, warnings
        )

    return ToolAuditResult(
        accepted=static_ok and interface_ok and action_ok,
        static_passed=static_ok,
        interface_passed=interface_ok,
        action_schema_passed=action_ok,
        errors=errors,
        warnings=warnings,
    )

  def _validate_static(
      self, candidate: GeneratedToolCandidate, errors: list[str]
  ) -> bool:
    if not candidate.generated_code.strip():
      errors.append("Generated code is empty.")
      return False
    try:
      tree = ast.parse(candidate.generated_code)
    except SyntaxError as exc:
      errors.append(f"Syntax error: {exc}")
      return False

    public_functions = []
    for node in ast.walk(tree):
      if isinstance(node, (ast.Import, ast.ImportFrom)):
        errors.append("Imports are not allowed in generated tools.")
      elif isinstance(node, ast.Call):
        call_name = self._call_name(node)
        if call_name in _DANGEROUS_CALL_NAMES:
          errors.append(f"Dangerous call is not allowed: {call_name}")
      elif isinstance(node, ast.Attribute):
        root_name = self._attribute_root_name(node)
        if root_name in _DANGEROUS_ROOT_NAMES:
          errors.append(f"Dangerous module access is not allowed: {root_name}")
      elif isinstance(node, ast.Global):
        errors.append("Global statements are not allowed.")
      elif isinstance(node, ast.Nonlocal):
        errors.append("Nonlocal statements are not allowed.")
      elif isinstance(node, ast.ClassDef):
        errors.append("Class definitions are not allowed.")

    for node in tree.body:
      if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
        public_functions.append(node.name)

    if candidate.function_name not in public_functions:
      errors.append(
          f'Generated code must define public function "{candidate.function_name}".'
      )

    if len(public_functions) != 1:
      errors.append("Generated tool must expose exactly one public function.")

    return not errors

  def _validate_interface(
      self,
      candidate: GeneratedToolCandidate,
      tool_fn: Any,
      errors: list[str],
      warnings: list[str],
  ) -> tuple[bool, bool]:
    if not candidate.validation_examples:
      warnings.append("No validation examples provided; using empty kwargs.")
      candidate_examples = [{"kwargs": {}, "expected_action_types": []}]
    else:
      candidate_examples = [
          {
              "kwargs": example.kwargs,
              "expected_action_types": example.expected_action_types,
          }
          for example in candidate.validation_examples
      ]

    interface_ok = True
    action_ok = True
    for example in candidate_examples:
      ctx = self._build_validation_context()
      try:
        actions = tool_fn(ctx, **example["kwargs"])
      except Exception as exc:  # pylint: disable=broad-exception-caught
        interface_ok = False
        errors.append(f"Tool execution failed for example {example['kwargs']}: {exc}")
        continue

      if not isinstance(actions, list):
        interface_ok = False
        errors.append("Generated tool must return a list of action dictionaries.")
        continue

      observed_action_types = []
      for action in actions:
        if not isinstance(action, dict):
          interface_ok = False
          errors.append("Each generated action must be a dictionary.")
          break
        try:
          observed = json_action.JSONAction(**action)
          observed_action_types.append(observed.action_type)
        except Exception as exc:  # pylint: disable=broad-exception-caught
          action_ok = False
          errors.append(f"Invalid JSONAction payload {action}: {exc}")
      expected_action_types = list(example["expected_action_types"])
      if expected_action_types and observed_action_types != expected_action_types:
        action_ok = False
        errors.append(
            "Expected action types {} but observed {}.".format(
                expected_action_types, observed_action_types
            )
        )

    return interface_ok, action_ok

  def _load_tool_function(self, code: str, function_name: str) -> Any:
    namespace: dict[str, Any] = {"__builtins__": _SAFE_BUILTINS}
    exec(code, namespace, namespace)  # pylint: disable=exec-used
    return namespace[function_name]

  def load_tool_function(self, code: str, function_name: str) -> Any:
    """Public loader used by runtime after validation."""
    return self._load_tool_function(code, function_name)

  def _call_name(self, node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
      return node.func.id
    if isinstance(node.func, ast.Attribute):
      return node.func.attr
    return None

  def _attribute_root_name(self, node: ast.Attribute) -> str | None:
    current = node
    while isinstance(current, ast.Attribute):
      current = current.value
    if isinstance(current, ast.Name):
      return current.id
    return None

  def _build_validation_context(self) -> ToolContext:
    editable = representation_utils.UIElement(
        text="Sample name",
        content_description=None,
        hint_text=None,
        is_editable=True,
        is_clickable=True,
        is_scrollable=False,
        is_long_clickable=False,
    )
    scrollable = representation_utils.UIElement(
        text="Scrollable list",
        content_description="list",
        hint_text=None,
        is_editable=False,
        is_clickable=False,
        is_scrollable=True,
        is_long_clickable=False,
    )
    return ToolContext(
        goal="Rename the note to shopping_list.",
        current_app="notes",
        ui_elements=[editable, scrollable],
        screen_size=(1080, 2400),
        extra={},
    )
