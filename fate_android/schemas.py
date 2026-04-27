"""Shared data structures for the isolated tool synthesis pipeline."""

from __future__ import annotations

import dataclasses
from typing import Any


@dataclasses.dataclass(slots=True)
class FailureSample:
  """Structured failed episode sample extracted from AndroidWorld checkpoints."""

  task_id: str
  task_template: str
  instruction: str
  final_status: str
  failure_summary: str
  action_history: list[dict[str, Any]] = dataclasses.field(default_factory=list)
  ui_history: list[dict[str, Any]] = dataclasses.field(default_factory=list)
  episode_length: int = 0
  source_path: str | None = None
  raw_episode: dict[str, Any] | None = None

  def to_dict(self) -> dict[str, Any]:
    return dataclasses.asdict(self)


@dataclasses.dataclass(slots=True)
class FailureDiagnosis:
  """LLM diagnosis that converts a failure sample into a tool requirement."""

  failure_type: str
  symptom: str
  root_cause: str
  tool_needed: str
  tool_requirement: str
  confidence: float = 0.0
  evidence_steps: list[int] = dataclasses.field(default_factory=list)

  def to_dict(self) -> dict[str, Any]:
    return dataclasses.asdict(self)


@dataclasses.dataclass(slots=True)
class ParameterSpec:
  """Structured parameter definition for a generated tool."""

  type_name: str
  required: bool = False
  description: str = ""
  default: Any = None
  enum: list[str] = dataclasses.field(default_factory=list)

  def to_dict(self) -> dict[str, Any]:
    return dataclasses.asdict(self)

  @classmethod
  def from_dict(cls, payload: dict[str, Any]) -> "ParameterSpec":
    return cls(
        type_name=str(payload.get("type_name", payload.get("type", "str"))),
        required=bool(payload.get("required", False)),
        description=str(payload.get("description", "")),
        default=payload.get("default"),
        enum=[str(item) for item in payload.get("enum", [])],
    )


@dataclasses.dataclass(slots=True)
class ValidationExample:
  """One interface-level example invocation for a generated tool."""

  kwargs: dict[str, Any] = dataclasses.field(default_factory=dict)
  expected_action_types: list[str] = dataclasses.field(default_factory=list)

  def to_dict(self) -> dict[str, Any]:
    return dataclasses.asdict(self)

  @classmethod
  def from_dict(cls, payload: dict[str, Any]) -> "ValidationExample":
    return cls(
        kwargs=dict(payload.get("kwargs", {})),
        expected_action_types=[
            str(item) for item in payload.get("expected_action_types", [])
        ],
    )


@dataclasses.dataclass(slots=True)
class GeneratedToolCandidate:
  """Tool candidate emitted by the Tool Builder Agent."""

  tool_name: str
  file_name: str
  function_name: str
  description: str
  failure_type: str
  tool_requirement: str
  parameters: dict[str, ParameterSpec] = dataclasses.field(default_factory=dict)
  validation_examples: list[ValidationExample] = dataclasses.field(
      default_factory=list
  )
  generated_code: str = ""

  def to_dict(self) -> dict[str, Any]:
    return {
        "tool_name": self.tool_name,
        "file_name": self.file_name,
        "function_name": self.function_name,
        "description": self.description,
        "failure_type": self.failure_type,
        "tool_requirement": self.tool_requirement,
        "parameters": {
            key: value.to_dict() for key, value in self.parameters.items()
        },
        "validation_examples": [
            example.to_dict() for example in self.validation_examples
        ],
        "generated_code": self.generated_code,
    }

  @classmethod
  def from_dict(cls, payload: dict[str, Any]) -> "GeneratedToolCandidate":
    parameters = {
        str(key): ParameterSpec.from_dict(value)
        for key, value in dict(payload.get("parameters", {})).items()
    }
    validation_examples = [
      ValidationExample.from_dict(item)
      for item in payload.get("validation_examples", [])
    ]
    return cls(
        tool_name=str(payload["tool_name"]),
        file_name=str(payload.get("file_name", f'{payload["tool_name"]}.py')),
        function_name=str(payload.get("function_name", payload["tool_name"])),
        description=str(payload.get("description", "")),
        failure_type=str(payload.get("failure_type", "unknown_failure")),
        tool_requirement=str(payload.get("tool_requirement", "")),
        parameters=parameters,
        validation_examples=validation_examples,
        generated_code=str(payload.get("generated_code", "")),
    )


@dataclasses.dataclass(slots=True)
class ToolAuditResult:
  """Validation result for a generated tool candidate."""

  accepted: bool
  static_passed: bool
  interface_passed: bool
  action_schema_passed: bool
  errors: list[str] = dataclasses.field(default_factory=list)
  warnings: list[str] = dataclasses.field(default_factory=list)

  def to_dict(self) -> dict[str, Any]:
    return dataclasses.asdict(self)


@dataclasses.dataclass(slots=True)
class ToolRegistryEntry:
  """Persisted metadata for a validated tool."""

  tool_name: str
  file: str
  function: str
  description: str
  parameters: dict[str, ParameterSpec]
  failure_type: str
  tool_requirement: str
  status: str = "validated"

  def to_dict(self) -> dict[str, Any]:
    return {
        "tool_name": self.tool_name,
        "file": self.file,
        "function": self.function,
        "description": self.description,
        "parameters": {
            key: value.to_dict() for key, value in self.parameters.items()
        },
        "failure_type": self.failure_type,
        "tool_requirement": self.tool_requirement,
        "status": self.status,
    }

  @classmethod
  def from_dict(cls, payload: dict[str, Any]) -> "ToolRegistryEntry":
    return cls(
        tool_name=str(payload["tool_name"]),
        file=str(payload["file"]),
        function=str(payload["function"]),
        description=str(payload.get("description", "")),
        parameters={
            str(key): ParameterSpec.from_dict(value)
            for key, value in dict(payload.get("parameters", {})).items()
        },
        failure_type=str(payload.get("failure_type", "unknown_failure")),
        tool_requirement=str(payload.get("tool_requirement", "")),
        status=str(payload.get("status", "validated")),
    )


@dataclasses.dataclass(slots=True)
class ToolBuildResult:
  """End-to-end output of the tool synthesis pipeline."""

  failure_sample: FailureSample
  diagnosis: FailureDiagnosis
  candidate: GeneratedToolCandidate
  audit_result: ToolAuditResult
  registry_entry: ToolRegistryEntry | None = None
  written_file: str | None = None

  def to_dict(self) -> dict[str, Any]:
    payload = {
        "failure_sample": self.failure_sample.to_dict(),
        "diagnosis": self.diagnosis.to_dict(),
        "candidate": self.candidate.to_dict(),
        "audit_result": self.audit_result.to_dict(),
        "written_file": self.written_file,
    }
    if self.registry_entry is not None:
      payload["registry_entry"] = self.registry_entry.to_dict()
    return payload
