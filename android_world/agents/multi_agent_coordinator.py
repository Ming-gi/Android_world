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

"""Multi-agent coordination system.

Coordinates between Allocation Agent, T3A, and M3A agents.
"""

import json
import time
from dataclasses import asdict, dataclass
from typing import Any, Optional

from absl import logging

from android_world.agents import allocation_agent
from android_world.agents import base_agent
from android_world.agents import infer
from android_world.env import interface


@dataclass
class MultiAgentResult:
  """Result of multi-agent execution.
  
  Attributes:
    success: Whether the task was completed successfully.
    selected_agent: Which agent was selected ('t3a' or 'm3a').
    allocation_decision: The allocation decision made.
    agent_result: The result from the selected agent.
    allocation_time: Time taken for allocation (seconds).
    execution_time: Time taken for execution (seconds).
    metadata: Additional metadata about the execution.
  """
  success: bool
  selected_agent: str
  allocation_decision: allocation_agent.AllocationDecision
  agent_result: Optional[base_agent.AgentInteractionResult]
  allocation_time: float
  execution_time: float
  metadata: dict[str, Any]


class MultiAgentCoordinator:
  """Coordinates multiple agents for task execution.
  
  This system uses an AllocationAgent to decide between T3A (text-only) and
  M3A (multimodal) agents for Android automation tasks.
  """
  
  def __init__(
      self,
      env: interface.AsyncEnv,
      allocation_llm: infer.LlmWrapper,
      t3a_llm: infer.LlmWrapper,
      m3a_llm: infer.MultimodalLlmWrapper,
      name: str = 'MultiAgentCoordinator',
  ):
    """Initialize the multi-agent coordinator.
    
    Args:
      env: The environment to interact with.
      allocation_llm: LLM for the allocation agent (typically DeepSeek).
      t3a_llm: LLM for T3A agent (text-only).
      m3a_llm: LLM for M3A agent (multimodal).
      name: Name of the coordinator.
    """
    self.env = env
    self.name = name
    
    # Initialize agents
    self.allocation_agent = allocation_agent.AllocationAgent(
        llm=allocation_llm,
        name='AllocationAgent',
    )
    
    # Import agents here to avoid circular dependencies
    from android_world.agents import m3a  # pylint: disable=g-import-not-at-top
    from android_world.agents import t3a  # pylint: disable=g-import-not-at-top
    
    self.t3a_agent = t3a.T3A(
        env=env,
        llm=t3a_llm,
        name='T3A',
    )
    
    self.m3a_agent = m3a.M3A(
        env=env,
        llm=m3a_llm,
        name='M3A',
    )
    
    self.execution_history = []
  
  def execute_task(
      self,
      task: str,
      max_steps: int = 10,
      enforce_agent_selection: Optional[str] = None,
  ) -> MultiAgentResult:
    """Execute a task using the multi-agent system.
    
    Args:
      task: The task description/goal.
      max_steps: Maximum number of steps for the selected agent.
      enforce_agent_selection: Force use of specific agent ('t3a' or 'm3a').
        If provided, allocation agent is skipped.
    
    Returns:
      MultiAgentResult with execution details.
    """
    logging.info('Starting multi-agent task execution: %s', task)
    
    metadata = {
        'task': task,
        'max_steps': max_steps,
        'enforce_agent_selection': enforce_agent_selection,
    }
    
    # Step 1: Allocation
    allocation_start_time = time.time()
    
    if enforce_agent_selection:
      # Skip allocation and use provided agent
      if enforce_agent_selection.lower() == 't3a':
        decision = allocation_agent.AllocationDecision(
            use_m3a=False,
            confidence=1.0,
            reasoning='Agent selection enforced by user.',
            task_classification='enforced',
        )
      elif enforce_agent_selection.lower() == 'm3a':
        decision = allocation_agent.AllocationDecision(
            use_m3a=True,
            confidence=1.0,
            reasoning='Agent selection enforced by user.',
            task_classification='enforced',
        )
      else:
        raise ValueError(
            f'Invalid agent selection: {enforce_agent_selection}. '
            'Must be "t3a" or "m3a".'
        )
    else:
      # Use allocation agent to decide
      decision = self.allocation_agent.allocate(task)
    
    allocation_time = time.time() - allocation_start_time
    
    # Step 2: Execute with selected agent
    execution_start_time = time.time()
    selected_agent_name = 'm3a' if decision.use_m3a else 't3a'
    selected_agent = self.m3a_agent if decision.use_m3a else self.t3a_agent
    
    # Reset and configure the agent
    selected_agent.reset(go_home_on_reset=False)
    selected_agent.set_max_steps(max_steps)
    
    # Run the agent
    agent_result = None
    success = False
    step_count = 0
    
    try:
      while step_count < max_steps:
        agent_result = selected_agent.step(task)
        step_count += 1
        
        logging.info('Agent step %d completed', step_count)
        
        if agent_result.done:
          success = True
          logging.info('Task completed successfully by %s', selected_agent_name)
          break
    
    except Exception as e:  # pylint: disable=broad-exception-caught
      logging.error('Error during agent execution: %s', e)
      metadata['error'] = str(e)
    
    execution_time = time.time() - execution_start_time
    
    # Prepare result
    result = MultiAgentResult(
        success=success,
        selected_agent=selected_agent_name,
        allocation_decision=decision,
        agent_result=agent_result,
        allocation_time=allocation_time,
        execution_time=execution_time,
        metadata=metadata,
    )
    
    # Store in history
    self.execution_history.append({
        'result': result,
        'step_count': step_count,
        'timestamp': time.time(),
    })
    
    logging.info(
        'Task execution completed. Success: %s, Agent: %s, '
        'Allocation time: %.2fs, Execution time: %.2fs',
        success,
        selected_agent_name,
        allocation_time,
        execution_time,
    )
    
    return result
  
  def get_execution_history(self) -> list[dict[str, Any]]:
    """Get the history of task executions.
    
    Returns:
      List of execution history entries.
    """
    return self.execution_history.copy()
  
  def get_allocation_history(self) -> list[dict[str, Any]]:
    """Get the history of allocation decisions.
    
    Returns:
      List of allocation history entries.
    """
    return self.allocation_agent.get_allocation_history()
  
  def reset_history(self) -> None:
    """Clear all history."""
    self.execution_history = []
    self.allocation_agent.reset_history()
  
  def export_execution_report(self, filepath: str) -> None:
    """Export execution history to JSON file.
    
    Args:
      filepath: Path to save the report.
    """
    report = {
        'coordinator_name': self.name,
        'execution_history': [],
        'allocation_history': self.get_allocation_history(),
    }
    
    for entry in self.execution_history:
      result = entry['result']
      report['execution_history'].append({
          'task': result.metadata.get('task'),
          'success': result.success,
          'selected_agent': result.selected_agent,
          'allocation_decision': asdict(result.allocation_decision),
          'allocation_time': result.allocation_time,
          'execution_time': result.execution_time,
          'step_count': entry.get('step_count'),
          'timestamp': entry.get('timestamp'),
      })
    
    with open(filepath, 'w', encoding='utf-8') as f:
      json.dump(report, f, indent=2, ensure_ascii=False)
    
    logging.info('Execution report exported to: %s', filepath)
