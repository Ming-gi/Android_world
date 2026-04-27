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

"""Run eval suite with multi-agent system.

This script runs the evaluation suite using the multi-agent coordinator
which automatically decides between T3A and M3A agents based on task type.

Example usage:
  python run_multi_agent.py --perform_emulator_setup=False --console_port=5554 \\
    --suite_family=android --tasks=ContactsAddContact \\
    --output_path=E:\\output
"""

from collections.abc import Sequence
import json
import os
import platform

from absl import app
from absl import flags
from absl import logging
from android_world import checkpointer as checkpointer_lib
from android_world import registry
from android_world import suite_utils
from android_world.agents import base_agent
from android_world.agents import infer
from android_world.agents import multi_agent_coordinator
from android_world.env import env_launcher
from android_world.env import interface

logging.set_verbosity(logging.WARNING)

os.environ['GRPC_VERBOSITY'] = 'ERROR'
os.environ['GRPC_TRACE'] = 'none'


def _find_adb_directory() -> str:
  """Returns the directory where adb is located."""
  potential_paths = [
      os.path.expanduser('~/Library/Android/sdk/platform-tools/adb'),
      os.path.expanduser('~/Android/Sdk/platform-tools/adb'),
      os.path.join(
          os.environ.get('LOCALAPPDATA', 'C:\\Users\\%USERNAME%\\AppData\\Local'),
          'Android\\Sdk\\platform-tools\\adb.exe',
      ),
      'C:\\Program Files\\Android\\Sdk\\platform-tools\\adb.exe',
      'E:\\Tool\\Android\\AndroidSDK\\platform-tools\\adb.exe',
  ]
  if platform.system() == 'Windows':
    for i in range(len(potential_paths)):
      if '%USERNAME%' in potential_paths[i]:
        potential_paths[i] = os.path.expandvars(potential_paths[i])
  for path in potential_paths:
    if os.path.isfile(path):
      return path
  raise EnvironmentError(
      'adb not found in the common Android SDK paths.'
  )


_ADB_PATH = flags.DEFINE_string(
    'adb_path',
    _find_adb_directory(),
    'Path to adb.',
)

_EMULATOR_SETUP = flags.DEFINE_boolean(
    'perform_emulator_setup',
    False,
    'Whether to perform emulator setup.',
)

_DEVICE_CONSOLE_PORT = flags.DEFINE_integer(
    'console_port',
    5554,
    'The console port of the running Android device.',
)

_SUITE_FAMILY = flags.DEFINE_enum(
    'suite_family',
    registry.TaskRegistry.ANDROID_WORLD_FAMILY,
    [
        registry.TaskRegistry.ANDROID_WORLD_FAMILY,
        registry.TaskRegistry.MINIWOB_FAMILY_SUBSET,
        registry.TaskRegistry.MINIWOB_FAMILY,
        registry.TaskRegistry.ANDROID_FAMILY,
        registry.TaskRegistry.INFORMATION_RETRIEVAL_FAMILY,
    ],
    'Suite family to run.',
)

_TASK_RANDOM_SEED = flags.DEFINE_integer(
    'task_random_seed', 30, 'Random seed for task randomness.'
)

_TASKS = flags.DEFINE_list(
    'tasks',
    None,
    'List of specific tasks to run.',
)

_N_TASK_COMBINATIONS = flags.DEFINE_integer(
    'n_task_combinations',
    1,
    'Number of task instances to run for each task template.',
)

_CHECKPOINT_DIR = flags.DEFINE_string(
    'checkpoint_dir',
    '',
    'The directory to save checkpoints.',
)

_OUTPUT_PATH = flags.DEFINE_string(
    'output_path',
    os.path.expanduser('~/android_world/runs'),
    'The path to save results to.',
)

_FIXED_TASK_SEED = flags.DEFINE_boolean(
    'fixed_task_seed',
    False,
    'Whether to use the same task seed for multiple combinations.',
)

# Multi-agent specific settings
_ALLOCATION_TEMPERATURE = flags.DEFINE_float(
    'allocation_temperature',
    0.1,
    'Temperature for allocation LLM (lower = more conservative).',
)

_AGENT_TEMPERATURE = flags.DEFINE_float(
    'agent_temperature',
    0.3,
    'Temperature for T3A/M3A agents.',
)

_MAX_STEPS_PER_TASK = flags.DEFINE_integer(
    'max_steps_per_task',
    30,
    'Maximum steps for each task.',
)

_ENABLE_AUTO_ALLOCATION = flags.DEFINE_boolean(
    'enable_auto_allocation',
    True,
    'Whether to use automatic agent allocation. False = random selection.',
)

_EXPORT_ALLOCATION_REPORT = flags.DEFINE_boolean(
    'export_allocation_report',
    True,
    'Whether to export allocation decision report.',
)


class MultiAgentWrapper(base_agent.EnvironmentInteractingAgent):
  """Wrapper for multi-agent coordinator to integrate with run.py."""
  
  def __init__(
      self,
      coordinator: multi_agent_coordinator.MultiAgentCoordinator,
      name: str = 'MultiAgent',
  ):
    """Initialize the wrapper.
    
    Args:
      coordinator: The multi-agent coordinator.
      name: Name of the agent.
    """
    super().__init__(env=coordinator.env, name=name)
    self.coordinator = coordinator
    self.current_step = 0
    self.current_goal = None
  
  def step(self, goal: str) -> base_agent.AgentInteractionResult:
    """Execute one step of the multi-agent system.
    
    Args:
      goal: The task goal.
    
    Returns:
      AgentInteractionResult.
    """
    self.current_goal = goal
    self.current_step += 1
    
    logging.info('MultiAgent step %d: %s', self.current_step, goal)
    
    # Execute task with multi-agent system
    result = self.coordinator.execute_task(
        task=goal,
        max_steps=_MAX_STEPS_PER_TASK.value,
    )
    
    # Log allocation decision
    decision = result.allocation_decision
    logging.info(
        'Allocation: %s (confidence: %.1f%%, classification: %s)',
        'M3A' if decision.use_m3a else 'T3A',
        decision.confidence * 100,
        decision.task_classification,
    )
    logging.info('Reasoning: %s', decision.reasoning)
    
    # Prepare result
    return base_agent.AgentInteractionResult(
        done=result.success,
        data={
            'success': result.success,
            'selected_agent': result.selected_agent,
            'allocation_decision': {
                'use_m3a': decision.use_m3a,
                'confidence': decision.confidence,
                'reasoning': decision.reasoning,
                'task_classification': decision.task_classification,
            },
            'allocation_time': result.allocation_time,
            'execution_time': result.execution_time,
        },
    )
  
  def reset(self, go_home_on_reset: bool = False) -> None:
    """Reset the agent."""
    super().reset(go_home_on_reset)
    self.current_step = 0


def _create_multi_agent_coordinator(
    env: interface.AsyncEnv,
) -> multi_agent_coordinator.MultiAgentCoordinator:
  """Create the multi-agent coordinator.
  
  Args:
    env: The environment.
  
  Returns:
    MultiAgentCoordinator instance.
  """
  # Create LLM wrappers
  allocation_llm = infer.DeepSeekWrapper(
      temperature=_ALLOCATION_TEMPERATURE.value
  )
  
  t3a_llm = infer.DeepSeekWrapper(
      temperature=_AGENT_TEMPERATURE.value
  )
  
  m3a_llm = infer.DeepSeekWrapper(
      temperature=_AGENT_TEMPERATURE.value
  )
  
  # Create coordinator
  coordinator = multi_agent_coordinator.MultiAgentCoordinator(
      env=env,
      allocation_llm=allocation_llm,
      t3a_llm=t3a_llm,
      m3a_llm=m3a_llm,
  )
  
  return coordinator


def _main() -> None:
  """Runs eval suite with multi-agent system."""
  logging.info('Setting up environment...')
  env = env_launcher.load_and_setup_env(
      console_port=_DEVICE_CONSOLE_PORT.value,
      emulator_setup=_EMULATOR_SETUP.value,
      adb_path=_ADB_PATH.value,
  )
  
  logging.info('Creating multi-agent coordinator...')
  coordinator = _create_multi_agent_coordinator(env)
  
  logging.info('Creating task suite...')
  task_registry = registry.TaskRegistry()
  suite = suite_utils.create_suite(
      task_registry.get_registry(family=_SUITE_FAMILY.value),
      n_task_combinations=_N_TASK_COMBINATIONS.value,
      seed=_TASK_RANDOM_SEED.value,
      tasks=_TASKS.value,
      use_identical_params=_FIXED_TASK_SEED.value,
  )
  suite.suite_family = _SUITE_FAMILY.value
  
  # Create wrapper agent
  agent = MultiAgentWrapper(
      coordinator=coordinator,
      name='MultiAgent',
  )
  
  if _CHECKPOINT_DIR.value:
    checkpoint_dir = _CHECKPOINT_DIR.value
  else:
    checkpoint_dir = checkpointer_lib.create_run_directory(_OUTPUT_PATH.value)
  
  logging.info(
      'Starting multi-agent eval with allocation_temp=%.1f, agent_temp=%.1f',
      _ALLOCATION_TEMPERATURE.value,
      _AGENT_TEMPERATURE.value,
  )
  logging.info('Writing results to: %s', checkpoint_dir)
  
  # Run the suite
  suite_utils.run(
      suite,
      agent,
      checkpointer=checkpointer_lib.IncrementalCheckpointer(checkpoint_dir),
      demo_mode=False,
  )
  
  # Export allocation report if requested
  if _EXPORT_ALLOCATION_REPORT.value:
    report_path = os.path.join(checkpoint_dir, 'allocation_report.json')
    coordinator.export_execution_report(report_path)
    logging.info('Allocation report exported to: %s', report_path)
  
  logging.info('Finished running multi-agent on %s family', _SUITE_FAMILY.value)
  env.close()


def main(argv: Sequence[str]) -> None:
  del argv
  _main()


if __name__ == '__main__':
  app.run(main)
