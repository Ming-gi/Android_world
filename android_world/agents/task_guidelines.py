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

"""Task-specific guidelines for agents.

This module stores task-specific guidelines that help agents better understand
and complete tasks. Guidelines are organized by task family and can be passed
to agents to enhance their performance.
"""

# Guidelines for MiniWoB tasks
MINIWOB_GUIDELINES = [
    (
        'This task is running in a mock app, you must stay in this app and'
        ' DO NOT use the `navigate_home` action.'
    ),
]

# Guidelines for Android native app tasks
ANDROID_GUIDELINES = [
    'TC TASK GUIDELINES:'
    '1. When need to OPEN APP, ALWAYS use `open_app` to open apps - this is the primary way to navigate. Do not use app drawer unless necessary.\n',
    '2. When need to RENAME FILE, Use `delete` to remove original text firstin text field. AlWAYS use delete all first.\n'
    '3. When need to DRAG THE PROGRESS BAR, use `drag_and_drop` action with start and end coordinates.\n',
    '4. When need to DRAW PICTURE, use `drag_and_drop` action with start and end coordinates.\n',
    '5. When need to TURN ON/OFF WIFI, you can go to the INTERNET settings to turn it on/off.\n',
    '6. When `long_press` the text field, you can `click` to choose paste or cut text in clipboard.\n',
    '7. When need to TAKE A VIDEO, you can try to right slide the camera to switch to video mode.\n',
    '8. When need to CREATE A TIMER, you can simply enter the time, for example, 1 hour 30 minutes 30 seconds, and then click the corresponding number 13030.\n',

    'Broccoli app：\n'
    '1. To distinguish dishes using heading text only, without relying on descriptive text.\n'
]

# Guidelines for Information Retrieval tasks
INFORMATION_RETRIEVAL_GUIDELINES = [
    '1. When need to OPEN APP, ALWAYS use `open_app` to open apps - this is the primary way to navigate. Do not use app drawer unless necessary.\n',
    '2. When need to RENAME FILE, Use `delete` to remove original text firstin text field. AlWAYS use delete all first.\n'
    '3. When need to DRAG THE PROGRESS BAR, use `drag_and_drop` action with start and end coordinates.\n',
    '4. When need to DRAW PICTURE, use `drag_and_drop` action with start and end coordinates.\n',
    '5. When need to TURN ON/OFF WIFI, you can go to the INTERNET settings to turn it on/off.\n',
    '6. When `long_press` the text field, you can `click` to choose paste or cut text in clipboard.\n',
    '7. When need to RENAME FILE, Use `delete` to remove original text first in text field. AlWAYS use delete all first.\n',
    '8. Scroll vertically or horizontally to find the date or keyword information.\n',

    'OpenTracks:'
    '1. Always use Search for sport by category.\n'
    '2. The displayed content shows all tracks that include this keyword.\n'

    'Joplin app:'
    '1. Top-left three lines icon - `click` to open Sidebar.\n'
    '2. Sidebar - Contains folder list; select folders there.\n'
    '3. Main area - to-dos or note content.\n'
    'When you need to switch folders: `click` sidebar → `click` folder name.\n'

    'Tasks app:'
    '1. According to the current date, you can filter tasks by due date.\n'
]


# Guidelines for generic web-based tasks
WEB_GUIDELINES = [
    'Navigate through web pages using links and buttons.',
    'Fill in forms carefully with correct information.',
    'Use browser navigation (back, forward) when appropriate.',
]


def get_guidelines(task_family: str | None) -> list[str] | None:
  """Get guidelines for a specific task family.
  
  Args:
    task_family: The task family name (e.g., 'miniwob', 'android', etc.)
  
  Returns:
    List of guidelines for the task family, or None if no specific guidelines.
  """
  if not task_family:
    return None
  
  if task_family.startswith('miniwob'):
    return MINIWOB_GUIDELINES
  elif task_family.startswith('android'):
    return ANDROID_GUIDELINES
  elif task_family.startswith('information_retrieval'):
    return INFORMATION_RETRIEVAL_GUIDELINES
  elif task_family.startswith('web'):
    return WEB_GUIDELINES
  
  return None
