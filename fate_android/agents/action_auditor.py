"""Deterministic action auditor for generated Android tool functions."""

from __future__ import annotations

from fate_android.schemas import GeneratedToolCandidate, ToolAuditResult
from fate_android.tools.validator import GeneratedToolValidator


class ActionAuditorAgent:
  """Audits generated tool functions against static and interface constraints."""

  def __init__(self, validator: GeneratedToolValidator | None = None):
    self.validator = validator or GeneratedToolValidator()

  def audit(self, candidate: GeneratedToolCandidate) -> ToolAuditResult:
    return self.validator.validate(candidate)
