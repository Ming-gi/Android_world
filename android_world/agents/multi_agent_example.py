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

"""Example usage of the multi-agent system with DeepSeek allocation.

This example demonstrates how to use the multi-agent coordinator with
DeepSeek LLM for task allocation between T3A and M3A agents.
"""

import os
from android_world.agents import infer
from android_world.agents import multi_agent_coordinator
from android_world.env import android_world_controller


def setup_llms():
  """Setup LLM wrappers.
  
  Returns:
    Tuple of (allocation_llm, t3a_llm, m3a_llm).
  
  Note:
    Make sure to set environment variables:
    - DEEPSEEK_API_KEY: Your DeepSeek API key
    - Optionally OPENAI_API_KEY or GCP_API_KEY for T3A/M3A
  """
  # DeepSeek for allocation
  allocation_llm = infer.DeepSeekWrapper(
      model_name='deepseek-chat',
      temperature=0.1,  # Low temperature for allocation
  )
  
  # T3A LLM (text-only) - can use DeepSeek or other LLM
  t3a_llm = infer.DeepSeekWrapper(
      model_name='deepseek-chat',
      temperature=0.3,
  )
  
  # M3A LLM (multimodal) - needs vision support
  # If using DeepSeek, it supports vision
  # Or can use GPT-4V, Gemini, etc.
  try:
    # Try DeepSeek vision if available
    m3a_llm = infer.DeepSeekWrapper(
        model_name='deepseek-chat',
        temperature=0.3,
    )
  except RuntimeError:
    # Fallback to other options
    print('DeepSeek not available, trying alternatives...')
    raise
  
  return allocation_llm, t3a_llm, m3a_llm


def main():
  """Example main function demonstrating multi-agent system usage."""
  
  # Setup environment
  if not os.environ.get('DEEPSEEK_API_KEY'):
    print('Please set DEEPSEEK_API_KEY environment variable')
    return
  
  print('Initializing multi-agent system...')
  
  # Setup LLMs
  allocation_llm, t3a_llm, m3a_llm = setup_llms()
  
  # Setup environment
  env = android_world_controller.AndroidWorldController()
  
  # Initialize coordinator
  coordinator = multi_agent_coordinator.MultiAgentCoordinator(
      env=env,
      allocation_llm=allocation_llm,
      t3a_llm=t3a_llm,
      m3a_llm=m3a_llm,
  )
  
  print('Multi-agent system initialized successfully!')
  
  # Example tasks
  example_tasks = [
      'What time is it currently?',
      'Open the calendar app and check tomorrow\'s schedule.',
      'Send a message to John saying "Hello".',
      'Take a screenshot and describe what you see on the screen.',
      'Change the phone\'s brightness to 50%.',
  ]
  
  print('\n' + '='*60)
  print('Running example tasks...')
  print('='*60)
  
  for i, task in enumerate(example_tasks, 1):
    print(f'\n[Task {i}] {task}')
    print('-' * 60)
    
    try:
      result = coordinator.execute_task(
          task=task,
          max_steps=5,
      )
      
      print(f'Agent Selected: {result.selected_agent.upper()}')
      print(f'Success: {result.success}')
      print(f'Allocation Decision:')
      print(f'  - Use M3A: {result.allocation_decision.use_m3a}')
      print(f'  - Confidence: {result.allocation_decision.confidence:.2%}')
      print(f'  - Classification: {result.allocation_decision.task_classification}')
      print(f'  - Reasoning: {result.allocation_decision.reasoning}')
      print(f'Performance:')
      print(f'  - Allocation time: {result.allocation_time:.2f}s')
      print(f'  - Execution time: {result.execution_time:.2f}s')
      
    except Exception as e:
      print(f'Error executing task: {e}')
  
  # Export report
  print('\n' + '='*60)
  print('Exporting execution report...')
  report_path = 'multi_agent_report.json'
  coordinator.export_execution_report(report_path)
  print(f'Report saved to: {report_path}')
  
  # Print statistics
  print('\n' + '='*60)
  print('Execution Statistics')
  print('='*60)
  history = coordinator.get_execution_history()
  print(f'Total tasks executed: {len(history)}')
  
  t3a_count = sum(1 for h in history if h['result'].selected_agent == 't3a')
  m3a_count = sum(1 for h in history if h['result'].selected_agent == 'm3a')
  success_count = sum(1 for h in history if h['result'].success)
  
  print(f'T3A used: {t3a_count} times')
  print(f'M3A used: {m3a_count} times')
  print(f'Successful tasks: {success_count}/{len(history)}')
  
  if history:
    avg_allocation_time = sum(h['result'].allocation_time for h in history) / len(history)
    avg_execution_time = sum(h['result'].execution_time for h in history) / len(history)
    print(f'Average allocation time: {avg_allocation_time:.2f}s')
    print(f'Average execution time: {avg_execution_time:.2f}s')


if __name__ == '__main__':
  main()
