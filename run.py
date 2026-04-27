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

"""Run eval suite.

The run.py module is used to run a suite of tasks, with configurable task
combinations, environment setups, and agent configurations. You can run specific
tasks or all tasks in the suite and customize various settings using the
command-line flags.
"""

from collections.abc import Sequence
import os
import platform

from absl import app
from absl import flags
from absl import logging
from android_world import checkpointer as checkpointer_lib
from android_world import registry
from android_world import suite_utils
from android_world.agents import base_agent
from android_world.agents import human_agent
from android_world.agents import infer
from android_world.agents import m3a
from android_world.agents import multi_agent_coordinator
from android_world.agents import random_agent
from android_world.agents import seeact
from android_world.agents import t3a
from android_world.agents import task_guidelines
from android_world.env import env_launcher
from android_world.env import interface
from android_world.utils import device_time_grounding

logging.set_verbosity(logging.WARNING)

os.environ['GRPC_VERBOSITY'] = 'ERROR'  # Only show errors
os.environ['GRPC_TRACE'] = 'none'  # Disable tracing


def _find_adb_directory() -> str:
  """Returns the directory where adb is located."""
  potential_paths = [
      os.path.expanduser('~/Library/Android/sdk/platform-tools/adb'),
      os.path.expanduser('~/Android/Sdk/platform-tools/adb'),
      os.path.join(os.environ.get('LOCALAPPDATA', 'C:\\Users\\%USERNAME%\\AppData\\Local'), 'Android\\Sdk\\platform-tools\\adb.exe'),  # Windows
      'C:\\Program Files\\Android\\Sdk\\platform-tools\\adb.exe',  # Windows默认路径
      # 添加用户自定义的ADB路径
      'E:\\Tool\\Android\\AndroidSDK\\platform-tools\\adb.exe',
  ]
  # 针对Windows还需要展开环境变量
  if platform.system() == 'Windows':
      for i in range(len(potential_paths)):
          if '%USERNAME%' in potential_paths[i]:
              potential_paths[i] = os.path.expandvars(potential_paths[i])
  for path in potential_paths:
    if os.path.isfile(path):
      return path
  raise EnvironmentError(
      'adb not found in the common Android SDK paths. Please install Android'
      " SDK and ensure adb is in one of the expected directories. If it's"
      ' already installed, point to the installed location.'
  )


_ADB_PATH = flags.DEFINE_string(
    'adb_path',
    _find_adb_directory(),
    'Path to adb. Set if not installed through SDK.',
)
_EMULATOR_SETUP = flags.DEFINE_boolean(
    'perform_emulator_setup',
    False,
    'Whether to perform emulator setup. This must be done once and only once'
    ' before running Android World. After an emulator is setup, this flag'
    ' should always be False.',
)
_DEVICE_CONSOLE_PORT = flags.DEFINE_integer(
    'console_port',
    5554,
    'The console port of the running Android device. This can usually be'
    ' retrieved by looking at the output of `adb devices`. In general, the'
    ' first connected device is port 5554, the second is 5556, and'
    ' so on.',
)

_SUITE_FAMILY = flags.DEFINE_enum(
    'suite_family',
    registry.TaskRegistry.ANDROID_WORLD_FAMILY,
    [
        # Families from the paper.
        registry.TaskRegistry.ANDROID_WORLD_FAMILY,
        registry.TaskRegistry.MINIWOB_FAMILY_SUBSET,
        # Other families for more testing.
        registry.TaskRegistry.MINIWOB_FAMILY,
        registry.TaskRegistry.ANDROID_FAMILY,
        registry.TaskRegistry.INFORMATION_RETRIEVAL_FAMILY,
    ],
    'Suite family to run. See registry.py for more information.',
)
_TASK_RANDOM_SEED = flags.DEFINE_integer(
    'task_random_seed', 30, 'Random seed for task randomness.'
)

_TASKS = flags.DEFINE_list(
    'tasks',
    None,
    'List of specific tasks to run in the given suite family. If None, run all'
    ' tasks in the suite family.',
)
_N_TASK_COMBINATIONS = flags.DEFINE_integer(
    'n_task_combinations',
    1,
    'Number of task instances to run for each task template.',
)

_CHECKPOINT_DIR = flags.DEFINE_string(
    'checkpoint_dir',
    '',
    'The directory to save checkpoints and resume evaluation from. If the'
    ' directory contains existing checkpoint files, evaluation will resume from'
    ' the latest checkpoint. If the directory is empty or does not exist, a new'
    ' directory will be created.',
)
_OUTPUT_PATH = flags.DEFINE_string(
    'output_path',
    os.path.expanduser('~/android_world/runs'),
    'The path to save results to if not resuming from a checkpoint is not'
    ' provided.',
)

# Agent specific.
_AGENT_NAME = flags.DEFINE_string('agent_name', 'm3a_gpt4v', help='Agent name.')
_QWEN_API_KEY = flags.DEFINE_string('qwen_api_key', None, help='Qwen API key. If not provided, will use QWEN_API_KEY environment variable.')
_CUSTOM_API_KEY = flags.DEFINE_string(
    'custom_api_key',
    None,
    help=(
        'API key for OpenAI-compatible custom provider. If not provided, '
        'will use CUSTOM_OPENAI_API_KEY environment variable.'
    ),
)
_CUSTOM_BASE_URL = flags.DEFINE_string(
    'custom_base_url',
    None,
    help=(
        'Base URL for OpenAI-compatible custom provider. If not provided, '
        'will use CUSTOM_OPENAI_BASE_URL environment variable.'
    ),
)
_CUSTOM_TEXT_MODEL = flags.DEFINE_string(
    'custom_text_model',
    'gpt-5',
    help='Text model name for OpenAI-compatible custom provider.',
)
_CUSTOM_VISION_MODEL = flags.DEFINE_string(
    'custom_vision_model',
    'gpt-5',
    help='Vision/multimodal model name for OpenAI-compatible custom provider.',
)
_ALLOCATION_TEMPERATURE = flags.DEFINE_float(
    'allocation_temperature',
    0.1,
    'Temperature for allocation LLM (only for multi_agent_auto).',
)
_AGENT_TEMPERATURE = flags.DEFINE_float(
    'agent_temperature',
    0.3,
    'Temperature for T3A/M3A agents in multi-agent mode.',
)
_FIXED_TASK_SEED = flags.DEFINE_boolean(
    'fixed_task_seed',
    False,
    'Whether to use the same task seed when running multiple task combinations'
    ' (n_task_combinations > 1).',
)


# MiniWoB is very lightweight and new screens/View Hierarchy load quickly.
_MINIWOB_TRANSITION_PAUSE = 0.2


def _get_agent(
    env: interface.AsyncEnv,
    family: str | None = None,
) -> base_agent.EnvironmentInteractingAgent:
  """Gets agent."""
  print('Initializing agent...')
  agent = None
  if _AGENT_NAME.value == 'human_agent':
    agent = human_agent.HumanAgent(env)
  elif _AGENT_NAME.value == 'random_agent':
    agent = random_agent.RandomAgent(env)
  # Gemini.
  elif _AGENT_NAME.value == 'm3a_gemini_gcp':
    agent = m3a.M3A(
        env, infer.GeminiGcpWrapper(model_name='gemini-1.5-pro-latest')
    )
  elif _AGENT_NAME.value == 't3a_gemini_gcp':
    agent = t3a.T3A(
        env, infer.GeminiGcpWrapper(model_name='gemini-1.5-pro-latest')
    )
  # GPT.
  elif _AGENT_NAME.value == 't3a_gpt4':
    agent = t3a.T3A(env, infer.Gpt4Wrapper('gpt-4'))
  elif _AGENT_NAME.value == 't3a_gpt4o':
    agent = t3a.T3A(env, infer.Gpt4Wrapper('gpt-4o'))
  elif _AGENT_NAME.value == 'm3a_gpt4':
    agent = m3a.M3A(env, infer.Gpt4Wrapper('gpt-4'))
  elif _AGENT_NAME.value == 'm3a_gpt4o':
    agent = m3a.M3A(env, infer.Gpt4Wrapper('gpt-4o'))
  elif _AGENT_NAME.value == 't3a_custom':
    agent = t3a.T3A(env, infer.OpenAICompatibleWrapper('gpt-5.4'))
  elif _AGENT_NAME.value == 'm3a_custom':
    agent = m3a.M3A(env, infer.OpenAICompatibleWrapper('claude-sonnet-4-6-thinking'))
  # DeepSeek
  elif _AGENT_NAME.value == 't3a_deepseek':
    agent = t3a.T3A(env, infer.DeepSeekWrapper('deepseek-chat'))
  elif _AGENT_NAME.value == 'm3a_deepseek':
    agent = m3a.M3A(env, infer.DeepSeekWrapper('deepseek-chat'))
  # Multi-agent auto allocation (using Qwen)
  elif _AGENT_NAME.value == 'multi_agent_auto':
    allocation_llm = infer.QwenWrapper(
        model_name='qwen-turbo',
        temperature=_ALLOCATION_TEMPERATURE.value,
        api_key=_QWEN_API_KEY.value
    )
    t3a_llm = infer.QwenWrapper(
        model_name='qwen-turbo',
        temperature=_AGENT_TEMPERATURE.value,
        api_key=_QWEN_API_KEY.value
    )
    m3a_llm = infer.QwenWrapper(
        model_name='qwen3-vl-plus',
        temperature=_AGENT_TEMPERATURE.value,
        api_key=_QWEN_API_KEY.value
    )
    
    coordinator = multi_agent_coordinator.MultiAgentCoordinator(
        env=env,
        allocation_llm=allocation_llm,
        t3a_llm=t3a_llm,
        m3a_llm=m3a_llm,
    )
    
    class _MultiAgentWrapper(base_agent.EnvironmentInteractingAgent):
      def __init__(self, coord):
        super().__init__(env=coord.env, name='MultiAgent')
        self.coordinator = coord
        self.step_count = 0
      
      def step(self, goal):
        import sys
        self.step_count += 1
        
        sys.stdout.write(f'\n>>> 执行任务步骤 #{self.step_count}\n')
        sys.stdout.flush()
        
        result = self.coordinator.execute_task(goal, max_steps=30)
        decision = result.allocation_decision
        agent_display = 'M3A (Qwen VL - 多模态)' if result.selected_agent == 'm3a' else 'T3A (Qwen Turbo - 纯文本)'
        
        output = f'\n{"="*70}\n'
        output += f'✓ [Agent分配决策结果]\n'
        output += f'  选择Agent: {agent_display}\n'
        output += f'  置信度: {decision.confidence:.1%}\n'
        output += f'  任务分类: {decision.task_classification}\n'
        output += f'  推理: {decision.reasoning[:100]}...\n'
        output += f'  执行结果: {"成功 ✓" if result.success else "失败 ✗"}\n'
        output += f'{"="*70}\n\n'
        
        sys.stdout.write(output)
        sys.stdout.flush()
        
        return base_agent.AgentInteractionResult(
            result.success,
            {'selected_agent': result.selected_agent,
             'allocation_confidence': decision.confidence,
             'task_classification': decision.task_classification,
             'reasoning': decision.reasoning},
        )
    
    agent = _MultiAgentWrapper(coordinator)
    import sys
    msg = '\n✓ 多智能体系统已初始化 (Qwen Allocation + T3A/M3A)\n  - Allocation Agent: Qwen Turbo (判断任务类型)\n  - T3A Agent: Qwen Turbo (纯文本任务)\n  - M3A Agent: Qwen VL-Plus (视觉任务)\n\n'
    sys.stdout.write(msg)
    sys.stdout.flush()
  elif _AGENT_NAME.value == 'multi_agent_custom':
    allocation_llm = infer.OpenAICompatibleWrapper(
        model_name=_CUSTOM_TEXT_MODEL.value,
        temperature=_ALLOCATION_TEMPERATURE.value,
        api_key=_CUSTOM_API_KEY.value,
        base_url=_CUSTOM_BASE_URL.value,
    )
    t3a_llm = infer.OpenAICompatibleWrapper(
        model_name=_CUSTOM_TEXT_MODEL.value,
        temperature=_AGENT_TEMPERATURE.value,
        api_key=_CUSTOM_API_KEY.value,
        base_url=_CUSTOM_BASE_URL.value,
    )
    m3a_llm = infer.OpenAICompatibleWrapper(
        model_name=_CUSTOM_VISION_MODEL.value,
        temperature=_AGENT_TEMPERATURE.value,
        api_key=_CUSTOM_API_KEY.value,
        base_url=_CUSTOM_BASE_URL.value,
    )

    coordinator = multi_agent_coordinator.MultiAgentCoordinator(
        env=env,
        allocation_llm=allocation_llm,
        t3a_llm=t3a_llm,
        m3a_llm=m3a_llm,
    )

    class _MultiAgentWrapper(base_agent.EnvironmentInteractingAgent):
      def __init__(self, coord):
        super().__init__(env=coord.env, name='MultiAgent')
        self.coordinator = coord
        self.step_count = 0

      def step(self, goal):
        self.step_count += 1
        result = self.coordinator.execute_task(goal, max_steps=30)
        decision = result.allocation_decision
        return base_agent.AgentInteractionResult(
            result.success,
            {
                'selected_agent': result.selected_agent,
                'allocation_confidence': decision.confidence,
                'task_classification': decision.task_classification,
                'reasoning': decision.reasoning,
            },
        )

    agent = _MultiAgentWrapper(coordinator)
  # Qwen
  elif _AGENT_NAME.value == 't3a_qwen':
    agent = t3a.T3A(env, infer.QwenWrapper('deepseek-v3.2', api_key=_QWEN_API_KEY.value))
  elif _AGENT_NAME.value == 'm3a_qwen':
    agent = m3a.M3A(env, infer.QwenWrapper('qwen3-vl-plus', api_key=_QWEN_API_KEY.value)) 
  # SeeAct.
  elif _AGENT_NAME.value == 'seeact':
    agent = seeact.SeeAct(env)

  if not agent:
    raise ValueError(f'Unknown agent: {_AGENT_NAME.value}')

  if agent.name in ['M3A', 'T3A', 'SeeAct'] and hasattr(agent, 'set_task_guidelines'):
    guidelines = task_guidelines.get_guidelines(family)
    if guidelines:
      agent.set_task_guidelines(guidelines)
  agent.name = _AGENT_NAME.value

  return agent


def _main() -> None:
  """Runs eval suite and gets rewards back."""
  env = env_launcher.load_and_setup_env(
      console_port=_DEVICE_CONSOLE_PORT.value,
      emulator_setup=_EMULATOR_SETUP.value,
      adb_path=_ADB_PATH.value,
  )

  # Initialize device time grounding to ensure agent can read device time
  device_time_grounding.refresh_device_time()
  print(f'设备时间已初始化: {device_time_grounding.get_device_date()}')

  n_task_combinations = _N_TASK_COMBINATIONS.value
  task_registry = registry.TaskRegistry()
  suite = suite_utils.create_suite(
      task_registry.get_registry(family=_SUITE_FAMILY.value),
      n_task_combinations=n_task_combinations,
      seed=_TASK_RANDOM_SEED.value,
      tasks=_TASKS.value,
      use_identical_params=_FIXED_TASK_SEED.value,
  )
  suite.suite_family = _SUITE_FAMILY.value

  agent = _get_agent(env, _SUITE_FAMILY.value)

  if _SUITE_FAMILY.value.startswith('miniwob'):
    # MiniWoB pages change quickly, don't need to wait for screen to stabilize.
    agent.transition_pause = _MINIWOB_TRANSITION_PAUSE
  else:
    agent.transition_pause = None

  if _CHECKPOINT_DIR.value:
    checkpoint_dir = _CHECKPOINT_DIR.value
  else:
    checkpoint_dir = checkpointer_lib.create_run_directory(_OUTPUT_PATH.value)

  print(
      f'Starting eval with agent {_AGENT_NAME.value} and writing to'
      f' {checkpoint_dir}'
  )
  suite_utils.run(
      suite,
      agent,
      checkpointer=checkpointer_lib.IncrementalCheckpointer(checkpoint_dir),
      demo_mode=False,
  )
  print(
      f'Finished running agent {_AGENT_NAME.value} on {_SUITE_FAMILY.value}'
      f' family. Wrote to {checkpoint_dir}.'
  )
  env.close()


def main(argv: Sequence[str]) -> None:
  del argv
  _main()


if __name__ == '__main__':
  app.run(main)
