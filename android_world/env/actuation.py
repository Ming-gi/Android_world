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

"""Utilies for actuation."""

import copy
import logging
import time
from typing import Any
from android_env import env_interface
from android_world.env import adb_utils
from android_world.env import android_world_controller
from android_world.env import json_action
from android_world.env import representation_utils


def _get_element_center(
    screen_elements: list[Any], index: int
) -> tuple[int, int]:
  """Returns the center coordinates for a screen element."""
  if index < 0 or index >= len(screen_elements):
    raise ValueError(
        f'Invalid element index: {index}, must be between 0 and'
        f' {len(screen_elements)-1}.'
    )
  element = screen_elements[index]
  if element.bbox_pixels is None:
    raise ValueError('Bbox is not present on element.')
  x, y = element.bbox_pixels.center
  return int(x), int(y)


def _normalize_draw_point(
    point: list[float | int], screen_size: tuple[int, int]
) -> tuple[int, int]:
  """Converts a draw point to screen coordinates.

  Points in [0, 1] are treated as normalized coordinates. Larger values are
  treated as absolute pixels.
  """
  screen_width, screen_height = screen_size
  x, y = point
  if 0 <= x <= 1 and 0 <= y <= 1:
    x = x * screen_width
    y = y * screen_height
  return int(x), int(y)


def _get_scroll_gesture_points(
    x_min: int,
    y_min: int,
    x_max: int,
    y_max: int,
    direction: str,
) -> tuple[int, int, int, int]:
  """Returns a shorter swipe path for controlled scroll gestures."""
  width = max(x_max - x_min, 1)
  height = max(y_max - y_min, 1)
  center_x = (x_min + x_max) // 2
  center_y = (y_min + y_max) // 2
  horizontal_offset = max(int(width * 0.3), 1)
  vertical_offset = max(int(height * 0.3), 1)

  if direction == 'down':
    return (
        center_x,
        min(y_max - 1, center_y + vertical_offset),
        center_x,
        max(y_min + 1, center_y - vertical_offset),
    )
  if direction == 'up':
    return (
        center_x,
        max(y_min + 1, center_y - vertical_offset),
        center_x,
        min(y_max - 1, center_y + vertical_offset),
    )
  if direction == 'right':
    return (
        max(x_min + 1, center_x - horizontal_offset),
        center_y,
        min(x_max - 1, center_x + horizontal_offset),
        center_y,
    )
  if direction == 'left':
    return (
        min(x_max - 1, center_x + horizontal_offset),
        center_y,
        max(x_min + 1, center_x - horizontal_offset),
        center_y,
    )
  raise ValueError(f'Invalid scroll direction: {direction}')


_SCROLL_DURATION_MS = 800


def execute_adb_action(
    action: json_action.JSONAction,
    screen_elements: list[Any],  # list[UIElement]
    screen_size: tuple[int, int],
    env: env_interface.AndroidEnvInterface,
) -> None:
  """Execute an action based on a JSONAction object.

  Args:
      action: JSONAction object containing the action to be executed.
      screen_elements: List of UI elements on the screen.
      screen_size: The (width, height) of the screen.
      env: The environment to execute the action in.
  """
  if action.action_type in ['click', 'double_tap', 'long_press']:
    idx = action.index
    x = action.x
    y = action.y
    if idx is not None:
      x, y = _get_element_center(screen_elements, idx)
      if action.action_type == 'click':
        adb_utils.tap_screen(x, y, env)
      elif action.action_type == 'double_tap':
        adb_utils.double_tap(x, y, env)
      else:
        adb_utils.long_press(x, y, env)
    elif x is not None and y is not None:
      x, y = int(x), int(y)
      if action.action_type == 'click':
        adb_utils.tap_screen(x, y, env)
      elif action.action_type == 'double_tap':
        adb_utils.double_tap(x, y, env)
      else:
        adb_utils.long_press(x, y, env)
    else:
      raise ValueError(f'Invalid click action: {action}')

  elif action.action_type == 'input_text':
    text = action.text
    if text:
      if action.index is not None or (
          action.x is not None and action.y is not None
      ):
        # First focus on enter text UI element.
        click_action = copy.deepcopy(action)
        click_action.action_type = 'click'
        execute_adb_action(click_action, screen_elements, screen_size, env)
        time.sleep(1.0)

      if action.clear_text:
        # Select all existing text and delete it.
        adb_utils.issue_generic_request(
            [
                'shell',
                'input',
                'keycombination',
                '113',
                '29',
                '&&',
                'input',
                'keyevent',
                '67',
            ],
            env,
        )
        time.sleep(1.0)

      adb_utils.type_text(text, env, timeout_sec=10)
      adb_utils.press_enter_button(env)
    else:
      logging.warning(
          'Input_text action indicated, but no text provided. No '
          'action will be executed.'
      )

  elif action.action_type == 'keyboard_enter':
    adb_utils.press_enter_button(env)

  elif action.action_type == 'navigate_home':
    adb_utils.press_home_button(env)

  elif action.action_type == 'navigate_back':
    adb_utils.press_back_button(env)

  elif action.action_type == json_action.PRESS_KEYBOARD:
    adb_utils.press_keyboard_generic(action.keycode, env)
  elif action.action_type == json_action.DRAG_AND_DROP:
    if action.touch_xy is not None and action.lift_xy is not None:
      touch_xy = action.touch_xy
      lift_xy = action.lift_xy
    elif action.touch_index is not None and action.lift_index is not None:
      touch_xy = _get_element_center(screen_elements, action.touch_index)
      lift_xy = _get_element_center(screen_elements, action.lift_index)
    else:
      logging.warning(
          'Drag and drop action indicated, but no coordinates or indexes'
          ' provided. No action will be executed.'
      )
      return
    command = adb_utils.generate_drag_and_drop_command(
        touch_xy[0],
        touch_xy[1],
        lift_xy[0],
        lift_xy[1],
        4000,
    )
    adb_utils.issue_generic_request(command, env)
  elif action.action_type == 'scroll':
    screen_width, screen_height = screen_size
    if action.index is not None:
      x_min, y_min, x_max, y_max = (
          max(screen_elements[action.index].bbox_pixels.x_min, 0),
          max(screen_elements[action.index].bbox_pixels.y_min, 0),
          min(screen_elements[action.index].bbox_pixels.x_max, screen_width),
          min(screen_elements[action.index].bbox_pixels.y_max, screen_height),
      )
    else:
      x_min, y_min, x_max, y_max = (0, 0, screen_width, screen_height)

    start_x, start_y, end_x, end_y = _get_scroll_gesture_points(
        x_min, y_min, x_max, y_max, action.direction
    )
    command = adb_utils.generate_swipe_command(
        int(start_x),
        int(start_y),
        int(end_x),
        int(end_y),
        _SCROLL_DURATION_MS,
    )
    adb_utils.issue_generic_request(command, env)

  elif action.action_type == 'swipe':  # Inverse of scroll.
    screen_width, screen_height = screen_size
    mid_x, mid_y = 0.5 * screen_width, 0.5 * screen_height
    direction = action.direction
    if direction == 'down':
      start_x, start_y = mid_x, 0
      end_x, end_y = mid_x, screen_height
    elif direction == 'up':
      start_x, start_y = mid_x, screen_height
      end_x, end_y = mid_x, 0
    elif direction == 'left':
      start_x, start_y = 0, mid_y
      end_x, end_y = screen_width, mid_y
    elif direction == 'right':
      start_x, start_y = screen_width, mid_y
      end_x, end_y = 0, mid_y
    else:
      print('Invalid direction')
      return
    command = adb_utils.generate_swipe_command(
        int(start_x), int(start_y), int(end_x), int(end_y), 500
    )
    adb_utils.issue_generic_request(command, env)

  elif action.action_type == 'open_app':
    app_name = action.app_name
    if app_name:
      adb_utils.launch_app(app_name, env)
    else:
      raise ValueError('No app name provided')
  #DELETE: Focus the element first if index or coordinates are provided.
  elif action.action_type == json_action.DELETE:
    if action.index is not None:
      click_action = copy.deepcopy(action)
      click_action.action_type = 'click'
      execute_adb_action(click_action, screen_elements, screen_size, env)
      time.sleep(0.3)
    elif action.x is not None and action.y is not None:
      click_action = copy.deepcopy(action)
      click_action.action_type = 'click'
      execute_adb_action(click_action, screen_elements, screen_size, env)
      time.sleep(0.3)

    # If clear_text flag is set, or delete_count indicates 'all' (or is None),
    # try to clear the entire input using select-all + delete sequence.
    if action.clear_text or action.delete_count is None or (
        isinstance(action.delete_count, str)
        and action.delete_count.lower() == 'all'
    ):
      # Use the same sequence used elsewhere to select-all then delete.
      adb_utils.issue_generic_request(
          [
              'shell',
              'input',
              'keycombination',
              '113',
              '29',
              '&&',
              'input',
              'keyevent',
              '67',
          ],
          env,
      )
      time.sleep(0.3)
    else:
      # Otherwise send individual delete keyevents delete_count times.
      try:
        delete_times = int(action.delete_count)
      except Exception:
        delete_times = 1
      for _ in range(delete_times):
        adb_utils.issue_generic_request(
            ['shell', 'input', 'keyevent', 'KEYCODE_DEL'], env
        )
        time.sleep(0.05)

  elif action.action_type == 'wait':
    time.sleep(1.0)

  elif action.action_type == json_action.DRAW:
    for start, end in zip(action.path, action.path[1:]):
      start_x, start_y = _normalize_draw_point(start, screen_size)
      end_x, end_y = _normalize_draw_point(end, screen_size)
      request = adb_utils.generate_swipe_command(
          start_x, start_y, end_x, end_y, duration_ms=50
      )
      adb_utils.issue_generic_request(request, env)

  elif action.action_type == json_action.LAUNCH_ADB_ACTIVITY:
    if action.activity_nickname == 'app_drawer':
      adb_utils.press_home_button(env)
      time.sleep(1.0)
      start_x, start_y = int(screen_size[0] / 2), int(screen_size[1] * 0.9)
      end_x = start_x
      end_y = int(0.3 * screen_size[1])
      request = adb_utils.generate_swipe_command(start_x, start_y, end_x, end_y)
      adb_utils.issue_generic_request(request, env)
    elif action.activity_nickname == 'quick_settings':
      start_x, start_y = int(screen_size[0] / 2), 30
      end_x = start_x
      end_y = int(0.3 * screen_size[1])
      request = adb_utils.generate_swipe_command(
          start_x, start_y, end_x, end_y, duration_ms=10
      )
      adb_utils.issue_generic_request(request, env)
  elif action.action_type == json_action.CHANGE_ORIENTATION:
    adb_utils.change_orientation(action.orientation, env)
  elif action.action_type == json_action.UNKNOWN:
    print('Unknown action type; no action will be executed. Try again...')
  else:
    print('Invalid action type')


def find_and_click_element(
    element_text: str,
    env: android_world_controller.AndroidWorldController,
    case_sensitive: bool = False,
):
  """Identifies element with element_text and clicks it.

  Args:
    element_text: Text of the UI element to click on.
    env: The Android env instance.
    case_sensitive: Whether to use case sensitivity when determining which UI
      element to tap.
  """
  # Find text.
  action = _wait_and_find_click_element(element_text, env, case_sensitive)

  ui_elements = env.get_ui_elements()
  screen_size = (0, 0)  # Unused, but required.
  execute_adb_action(action, ui_elements, screen_size, env)


def _wait_and_find_click_element(
    target_text: str,
    env: android_world_controller.AndroidWorldController,
    case_sensitive: bool,
    dist_threshold: int = 1,  # Allow one character difference.
) -> json_action.JSONAction:
  """Wait for the screen to update until "element_text" appears."""
  ui_elements = env.get_ui_elements()
  element, distance = _find_target_element(
      ui_elements, target_text, case_sensitive
  )
  start = time.time()
  current = time.time()
  while current - start < 10:
    if distance <= dist_threshold:
      return json_action.JSONAction(action_type='click', index=element)
    ui_elements = env.get_ui_elements()
    element, distance = _find_target_element(
        ui_elements, target_text, case_sensitive
    )
    current = time.time()
  raise ValueError(f'Target text "{target_text}" not found.')


def _find_target_element(
    ui_elements: list[representation_utils.UIElement],
    target_text: str,
    case_sensitive: bool,
) -> tuple[int, int]:
  """Determine the UI element with the closest match to target_text, by looking at the `text` and `content_description` of each UI element."""
  best_match_index = -1
  lowest_distance = int(1e9)

  for i, element in enumerate(ui_elements):
    for attr in [element.text, element.content_description]:
      if attr is not None:
        if case_sensitive:
          distance = _levenshtein_distance(target_text, attr)
        else:
          distance = _levenshtein_distance(target_text.lower(), attr.lower())
        if distance < lowest_distance:
          lowest_distance = distance
          best_match_index = i

  return (best_match_index, lowest_distance)


def _levenshtein_distance(s1: str, s2: str) -> int:
  """Compute the Levenshtein distance between two strings."""
  if len(s1) < len(s2):
    s1, s2 = s2, s1

  if not s2:
    return len(s1)

  previous_row = range(len(s2) + 1)
  for i, c1 in enumerate(s1):
    current_row = [i + 1]
    for j, c2 in enumerate(s2):
      insertions = previous_row[j + 1] + 1
      deletions = current_row[j] + 1
      substitutions = previous_row[j] + (c1 != c2)
      current_row.append(min(insertions, deletions, substitutions))
    previous_row = current_row

  return previous_row[-1]
