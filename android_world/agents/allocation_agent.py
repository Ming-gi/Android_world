# Copyright 2025 The android_world Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Allocation Agent for multi-agent system.

This agent decides whether to use T3A (text-only) or M3A (multimodal) agent
based on task characteristics.
"""

from dataclasses import dataclass
from typing import Any, Optional

from absl import logging

from android_world.agents import infer


@dataclass
class AllocationDecision:
  """Decision result from allocation agent.
  
  Attributes:
    use_m3a: True if M3A should be used, False if T3A should be used.
    confidence: Confidence score (0-1) of the decision.
    reasoning: Explanation for the decision.
    task_classification: Classification of the task (e.g., "visual", "text", "mixed").
  """
  use_m3a: bool
  confidence: float
  reasoning: str
  task_classification: str


class AllocationAgent:
  """Multi-agent allocation agent.
  
  This agent analyzes tasks and decides which agent (T3A or M3A) should
  handle them. Uses DeepSeek LLM for intelligent decision making.
  """
  
  ALLOCATION_PROMPT_TEMPLATE = (
      'You are a task allocation agent. Your job is to determine whether a given '
      'Android automation task should be handled by:\n'
      '1. T3A (Text-only agent) - Best for tasks that don\'t require visual understanding\n'
      '2. M3A (Multimodal agent) - Best for tasks that require visual understanding and analysis\n\n'
      'Task characteristics for choosing the right agent:\n'
      'Use T3A if:\n'
      '- The task involves primarily text-based operations\n'
      '- The task requires simple navigation and text input\n'
      '- The task doesn\'t require visual element recognition or analysis\n'
      '- The task is straightforward with clear text-based workflows\n\n'
      'Use M3A if:\n'
      '- The task requires visual understanding of the screen layout\n'
      '- The task involves visual element detection and recognition\n'
      '- The task requires analyzing screenshots or visual content\n'
      '- The task is complex with unclear navigation or multiple visual cues\n'
      '- The task requires OCR or visual document analysis\n\n'
      'Now analyze the following task and make a decision:\n'
      'Task: {task}\n\n'
      'Provide your decision in the following JSON format:\n'
      '{{\n'
      '  "use_m3a": <true or false>,\n'
      '  "confidence": <0.0 to 1.0>,\n'
      '  "reasoning": "<brief explanation of why you made this choice>",\n'
      '  "task_classification": "<visual/text/mixed/other>"\n'
      '}}\n\n'
      'Your decision:\n'
  )
  
  def __init__(
      self,
      llm: infer.LlmWrapper,
      name: str = 'AllocationAgent',
  ):
    """Initialize the allocation agent.
    
    Args:
      llm: The LLM wrapper to use for decision making.
      name: Name of the agent.
    """
    self.llm = llm
    self.name = name
    self.allocation_history = []
  
  def allocate(self, task: str) -> AllocationDecision:
    """Allocate a task to the appropriate agent.
    
    Args:
      task: The task description/goal.
    
    Returns:
      AllocationDecision with agent choice and reasoning.
    
    Raises:
      ValueError: If LLM response cannot be parsed.
      RuntimeError: If LLM call fails.
    """
    logging.info('Analyzing task for allocation: %s', task)
    
    prompt = self.ALLOCATION_PROMPT_TEMPLATE.format(task=task)
    
    # Call LLM
    response, is_safe, raw_response = self.llm.predict(prompt)
    
    if not response or response == infer.ERROR_CALLING_LLM:
      raise RuntimeError(f'Failed to call LLM: {response}')
    
    # Parse the response
    decision = self._parse_allocation_response(response)
    
    # Store in history
    self.allocation_history.append({
        'task': task,
        'decision': decision,
        'llm_response': response,
        'is_safe': is_safe,
    })
    
    logging.info(
        'Task allocation decision: use_m3a=%s, confidence=%.2f, classification=%s',
        decision.use_m3a,
        decision.confidence,
        decision.task_classification,
    )
    
    return decision
  
  def _parse_allocation_response(self, response: str) -> AllocationDecision:
    """Parse the LLM response into an AllocationDecision.
    
    Args:
      response: The LLM response string.
    
    Returns:
      AllocationDecision object.
    
    Raises:
      ValueError: If response cannot be parsed.
    """
    import json
    import re
    
    # Extract JSON from response
    json_match = re.search(r'\{[\s\S]*\}', response)
    if not json_match:
      raise ValueError(f'No JSON found in response: {response}')
    
    try:
      json_str = json_match.group()
      parsed = json.loads(json_str)
      
      # Validate required fields
      required_fields = ['use_m3a', 'confidence', 'reasoning', 'task_classification']
      for field in required_fields:
        if field not in parsed:
          raise ValueError(f'Missing required field: {field}')
      
      # Ensure confidence is between 0 and 1
      confidence = float(parsed['confidence'])
      if not 0.0 <= confidence <= 1.0:
        confidence = min(1.0, max(0.0, confidence))
      
      return AllocationDecision(
          use_m3a=bool(parsed['use_m3a']),
          confidence=confidence,
          reasoning=str(parsed['reasoning']),
          task_classification=str(parsed['task_classification']),
      )
    
    except json.JSONDecodeError as e:
      raise ValueError(f'Failed to parse JSON response: {e}') from e
  
  def get_allocation_history(self) -> list[dict[str, Any]]:
    """Get the history of allocations.
    
    Returns:
      List of allocation history entries.
    """
    return self.allocation_history.copy()
  
  def reset_history(self) -> None:
    """Clear the allocation history."""
    self.allocation_history = []
