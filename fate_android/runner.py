"""End-to-end orchestration for failure-driven tool synthesis."""

from __future__ import annotations

import os

from fate_android.agents.action_auditor import ActionAuditorAgent
from fate_android.agents.failure_analyst import FailureAnalystAgent
from fate_android.agents.tool_builder import ToolBuilderAgent
from fate_android.failure_collector import FailureCollector
from fate_android.llm import TextLlm
from fate_android.schemas import FailureSample, ToolBuildResult
from fate_android.tools.registry import ToolRegistry
from fate_android.tools.validator import GeneratedToolValidator


class FateAndroidPipeline:
  """Failure-driven automatic tool synthesis pipeline."""

  def __init__(
      self,
      llm: TextLlm,
      workspace_dir: str,
      collector: FailureCollector | None = None,
      validator: GeneratedToolValidator | None = None,
  ):
    self.llm = llm
    self.workspace_dir = workspace_dir
    self.collector = collector or FailureCollector()
    self.validator = validator or GeneratedToolValidator()
    self.failure_analyst = FailureAnalystAgent(llm)
    self.tool_builder = ToolBuilderAgent(llm)
    self.action_auditor = ActionAuditorAgent(self.validator)

    self.generated_dir = os.path.join(workspace_dir, "tools", "generated")
    self.registry_path = os.path.join(workspace_dir, "tools", "registry.json")
    os.makedirs(self.generated_dir, exist_ok=True)
    if not os.path.isfile(self.registry_path):
      os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
      with open(self.registry_path, "w", encoding="utf-8") as handle:
        handle.write("{}\n")
    self.registry = ToolRegistry(self.registry_path)

  def synthesize_from_failure(self, sample: FailureSample) -> ToolBuildResult:
    diagnosis = self.failure_analyst.analyze(sample)
    candidate = self.tool_builder.build(sample, diagnosis)
    audit_result = self.action_auditor.audit(candidate)
    registry_entry = None
    written_file = None
    if audit_result.accepted:
      written_file = self._write_tool(candidate)
      registry_entry = self.registry.register(candidate, written_file)
    return ToolBuildResult(
        failure_sample=sample,
        diagnosis=diagnosis,
        candidate=candidate,
        audit_result=audit_result,
        registry_entry=registry_entry,
        written_file=written_file,
    )

  def synthesize_from_checkpoint_dir(
      self, checkpoint_dir: str, max_samples: int | None = None
  ) -> list[ToolBuildResult]:
    samples = self.collector.collect_from_checkpoint_dir(checkpoint_dir)
    if max_samples is not None:
      samples = samples[:max_samples]
    return [self.synthesize_from_failure(sample) for sample in samples]

  def _write_tool(self, candidate) -> str:
    file_path = os.path.join(self.generated_dir, candidate.file_name)
    with open(file_path, "w", encoding="utf-8", newline="\n") as handle:
      handle.write(candidate.generated_code.rstrip() + "\n")
    return file_path
