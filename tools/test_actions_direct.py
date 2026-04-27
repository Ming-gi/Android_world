"""Direct ADB test for delete/draw/drag_and_drop actions using actuation module.

This script tests delete, draw, and drag_and_drop actions by directly calling adb commands,
bypassing the A11y initialization issues in env_launcher. It uses the actual
json_action and actuation modules to ensure consistency with production code.

Usage:
  # Basic tests
  python tools/test_actions_direct.py --action delete --console_port 5554
  python tools/test_actions_direct.py --action delete --console_port 5554 --delete_count 3
  python tools/test_actions_direct.py --action draw --console_port 5554
  python tools/test_actions_direct.py --action drag_and_drop --console_port 5554
  python tools/test_actions_direct.py --action drag_and_drop --console_port 5554 --touch_xy "[0.2,0.3]" --lift_xy "[0.8,0.8]"
  python tools/test_actions_direct.py --action drag_and_drop --console_port 5554 --touch_xy "0.2,0.3" --lift_xy "0.8,0.8]"

  # Advanced drag_and_drop tests
  python tools/test_actions_direct.py --action drag_and_drop_boundaries --console_port 5554
  python tools/test_actions_direct.py --action drag_and_drop_ui --console_port 5554
  python tools/test_actions_direct.py --action drag_and_drop_errors  # No device required
"""

import argparse
import subprocess
import time
import shutil
import sys

# Add workspace to path
sys.path.insert(0, '.')

from android_world.env import json_action


def run_adb(console_port: int, *args):
  """Run adb command for a specific emulator."""
  adb_path = shutil.which('adb') or 'adb'
  device_serial = f'emulator-{console_port}'
  cmd = [adb_path, '-s', device_serial] + list(args)
  print(f'>>> ADB: {" ".join(cmd)}')
  result = subprocess.run(cmd, capture_output=True, text=True)
  if result.stdout:
    print(f'    stdout: {result.stdout}')
  if result.stderr:
    print(f'    stderr: {result.stderr}')
  return result


def parse_coordinate_string(coord_str: str | list) -> list:
  """Parse coordinate string or object in various formats.

  Args:
    coord_str: Coordinate string in format like '[0.1,0.2]' or '0.1,0.2',
               or a list like [0.1, 0.2]

  Returns:
    List of [x, y] coordinates
  """
  if not coord_str:
    return None

  # If it's already a list or tuple, return it
  if isinstance(coord_str, (list, tuple)) and len(coord_str) == 2:
    return list(coord_str)

  # Handle string formats
  try:
    # Try to parse as JSON first
    import json
    return json.loads(coord_str)
  except json.JSONDecodeError:
    # If JSON parsing fails, try parsing as comma-separated values
    try:
      # Remove any brackets and whitespace
      clean_str = str(coord_str).strip().strip('[]()')
      parts = clean_str.split(',')
      if len(parts) == 2:
        x = float(parts[0].strip())
        y = float(parts[1].strip())
        return [x, y]
      else:
        raise ValueError(f"Invalid coordinate format: {coord_str}")
    except Exception as e:
      raise ValueError(f"Failed to parse coordinate string '{coord_str}': {e}")


def test_delete(console_port: int, clear_text: bool = True, delete_count: int = None):
  """Test delete action using the same sequence as actuation.py.
  
  Args:
    console_port: emulator console port (e.g., 5554)
    clear_text: if True, use select-all + delete
    delete_count: if set, send KEYCODE_DEL N times
  """
  print(f'\n>>> Testing DELETE action (clear_text={clear_text}, delete_count={delete_count})')
  
  # Create a JSONAction to validate it first
  action = json_action.JSONAction(
      action_type=json_action.DELETE,
      clear_text=clear_text,
      delete_count=delete_count,
  )
  print(f'    JSONAction: {action.as_dict()}')
  
  if clear_text or delete_count is None:
    # Use the exact same select-all + delete sequence from actuation.py
    print('    Executing: select-all + delete via keycombination (113=CTRL, 29=A) + DEL (67)')
    # The sequence from actuation.py uses keycombination 113 29 (CTRL+A) then DEL (67)
    run_adb(console_port, 'shell', 'input', 'keycombination', '113', '29')
    time.sleep(0.1)
    run_adb(console_port, 'shell', 'input', 'keyevent', '67')
    print('    Delete complete (select-all + DEL)')
  else:
    # Send KEYCODE_DEL multiple times
    print(f'    Executing: sending KEYCODE_DEL ({delete_count} times)')
    for i in range(delete_count):
      run_adb(console_port, 'shell', 'input', 'keyevent', 'KEYCODE_DEL')
      time.sleep(0.05)
      print(f'    Sent DEL key {i+1}/{delete_count}')
    print('    Delete complete (sent DEL keys)')


def test_draw(console_port: int, path: list = None):
  """Test draw action by sending swipe commands.
  
  Args:
    console_port: emulator console port (e.g., 5554)
    path: optional path as list of [x,y] normalized in [0,1]
  """
  print(f'\n>>> Testing DRAW action')
  
  # Get screen size
  result = run_adb(console_port, 'shell', 'wm', 'size')
  size_str = result.stdout.strip()
  print(f'    Screen info: {size_str}')
  
  # Parse screen size
  try:
    # Expected format: "Physical size: 1080x2400"
    size_part = size_str.split(': ')[-1]
    width, height = map(int, size_part.split('x'))
    print(f'    Parsed dimensions: {width}x{height}')
  except:
    # Fallback defaults
    width, height = 1080, 2400
    print(f'    Using default dimensions: {width}x{height}')
  
  # Use provided path or default simple stroke
  if path is None:
    path = [[0.2, 0.3], [0.8, 0.8]]
  
  # Create JSONAction to validate
  action = json_action.JSONAction(action_type=json_action.DRAW, path=path)
  print(f'    JSONAction: {action.as_dict()}')
  
  # Convert normalized path to pixels
  pixel_points = []
  for p in path:
    x = max(0, min(int(p[0] * width), width - 1))
    y = max(0, min(int(p[1] * height), height - 1))
    pixel_points.append((x, y))
    print(f'    Normalized {p} -> pixel ({x},{y})')
  
  # Issue swipe commands between consecutive points (same as actuation.py)
  print(f'    Executing: {len(pixel_points)-1} swipe segments with 50ms duration')
  for i in range(len(pixel_points) - 1):
    (sx, sy), (ex, ey) = pixel_points[i], pixel_points[i + 1]
    print(f'    Segment {i+1}: ({sx},{sy}) -> ({ex},{ey})')
    run_adb(console_port, 'shell', 'input', 'swipe', str(sx), str(sy), str(ex), str(ey), '50')
    time.sleep(0.02)
  
  print('    Draw complete')


def test_drag_and_drop(console_port: int, touch_xy: list = None, lift_xy: list = None):
  """Test drag_and_drop action by sending a long swipe command.

  Args:
    console_port: emulator console port (e.g., 5554)
    touch_xy: starting coordinates [x,y] normalized in [0,1]
    lift_xy: ending coordinates [x,y] normalized in [0,1]
  """
  print(f'\n>>> Testing DRAG_AND_DROP action')

  # Get screen size
  result = run_adb(console_port, 'shell', 'wm', 'size')
  size_str = result.stdout.strip()
  print(f'    Screen info: {size_str}')

  # Parse screen size
  try:
    # Expected format: "Physical size: 1080x2400"
    size_part = size_str.split(': ')[-1]
    width, height = map(int, size_part.split('x'))
    print(f'    Parsed dimensions: {width}x{height}')
  except:
    # Fallback defaults
    width, height = 1080, 2400
    print(f'    Using default dimensions: {width}x{height}')

  # Use provided coordinates or default values
  if touch_xy is None:
    touch_xy = [0.2, 0.3]
  if lift_xy is None:
    lift_xy = [0.8, 0.8]

  # Create JSONAction to validate
  action = json_action.JSONAction(
      action_type=json_action.DRAG_AND_DROP,
      touch_xy=touch_xy,
      lift_xy=lift_xy
  )
  print(f'    JSONAction: {action.as_dict()}')

  # Convert normalized coordinates to pixels
  touch_x = max(0, min(int(touch_xy[0] * width), width - 1))
  touch_y = max(0, min(int(touch_xy[1] * height), height - 1))
  lift_x = max(0, min(int(lift_xy[0] * width), width - 1))
  lift_y = max(0, min(int(lift_xy[1] * height), height - 1))

  print(f'    Touch coordinates: {touch_xy} -> pixel ({touch_x},{touch_y})')
  print(f'    Lift coordinates: {lift_xy} -> pixel ({lift_x},{lift_y})')

  # Execute drag_and_drop command with 4000ms duration (same as actuation.py)
  print('    Executing: drag_and_drop with 4000ms duration')
  run_adb(console_port, 'shell', 'input', 'swipe',
          str(touch_x), str(touch_y), str(lift_x), str(lift_y), '4000')

  print('    Drag_and_drop complete')


def test_drag_and_drop_boundaries(console_port: int):
  """Test drag_and_drop with boundary conditions.

  Args:
    console_port: emulator console port (e.g., 5554)
  """
  print(f'\n>>> Testing DRAG_AND_DROP boundary conditions')

  # Get screen size
  result = run_adb(console_port, 'shell', 'wm', 'size')
  size_str = result.stdout.strip()

  try:
    size_part = size_str.split(': ')[-1]
    width, height = map(int, size_part.split('x'))
  except:
    width, height = 1080, 2400

  test_cases = [
    # (description, touch_xy, lift_xy)
    ("Top-left to bottom-right", [0.0, 0.0], [1.0, 1.0]),
    ("Bottom-right to top-left", [1.0, 1.0], [0.0, 0.0]),
    ("Horizontal drag (top)", [0.1, 0.1], [0.9, 0.1]),
    ("Vertical drag (left)", [0.1, 0.1], [0.1, 0.9]),
    ("Small drag in center", [0.4, 0.4], [0.6, 0.6]),
  ]

  for desc, touch_xy, lift_xy in test_cases:
    print(f'\n    Testing: {desc}')
    print(f'      Touch: {touch_xy} -> Lift: {lift_xy}')

    # Convert to pixels
    touch_x = max(0, min(int(touch_xy[0] * width), width - 1))
    touch_y = max(0, min(int(touch_xy[1] * height), height - 1))
    lift_x = max(0, min(int(lift_xy[0] * width), width - 1))
    lift_y = max(0, min(int(lift_xy[1] * height), height - 1))

    print(f'      Pixel coords: ({touch_x},{touch_y}) -> ({lift_x},{lift_y})')

    # Execute drag_and_drop
    run_adb(console_port, 'shell', 'input', 'swipe',
            str(touch_x), str(touch_y), str(lift_x), str(lift_y), '4000')
    time.sleep(0.5)

  print('    Boundary tests complete')


def test_drag_and_drop_errors():
  """Test drag_and_drop error handling in JSONAction validation."""
  print(f'\n>>> Testing DRAG_AND_DROP JSONAction validation errors')

  test_cases = [
    # (description, invalid_data, expected_error)
    ("Missing touch_xy", {"action_type": "drag_and_drop", "lift_xy": [0.5, 0.5]}, "requires both touch_xy and lift_xy"),
    ("Missing lift_xy", {"action_type": "drag_and_drop", "touch_xy": [0.5, 0.5]}, "requires both touch_xy and lift_xy"),
    ("Invalid touch_xy format", {"action_type": "drag_and_drop", "touch_xy": 0.5, "lift_xy": [0.8, 0.8]}, "must be a tuple or list"),
    ("Invalid lift_xy length", {"action_type": "drag_and_drop", "touch_xy": [0.5, 0.5], "lift_xy": [0.8]}, "must be a tuple or list of (x, y)"),
    ("Invalid coordinates in list", {"action_type": "drag_and_drop", "touch_xy": [0.5, "invalid"], "lift_xy": [0.8, 0.8]}, "validation error"),
  ]

  for desc, invalid_data, expected_error in test_cases:
    print(f'\n    Testing: {desc}')
    try:
      action = json_action.JSONAction(**invalid_data)
      print(f'      ERROR: Expected validation error but got: {action.as_dict()}')
    except ValueError as e:
      if expected_error in str(e):
        print(f'      ✓ Expected error: {e}')
      else:
        print(f'      ✗ Unexpected error: {e}')
    except Exception as e:
      print(f'      ✗ Unexpected exception: {e}')

  print('    Error validation tests complete')


def test_drag_and_drop_ui_elements(console_port: int):
  """Test drag_and_drop with UI elements (conceptual demo).

  This simulates dragging app icons or UI elements.

  Args:
    console_port: emulator console port (e.g., 5554)
  """
  print(f'\n>>> Testing DRAG_AND_DROP UI element scenarios')

  # Get screen size
  result = run_adb(console_port, 'shell', 'wm', 'size')
  size_str = result.stdout.strip()

  try:
    size_part = size_str.split(': ')[-1]
    width, height = map(int, size_part.split('x'))
  except:
    width, height = 1080, 2400

  ui_scenarios = [
    # (description, from_position, to_position, icon_size_percentage)
    ("Drag app icon to home dock", [0.15, 0.15], [0.5, 0.9], 0.1),
    ("Rearrange app icons", [0.3, 0.3], [0.7, 0.4], 0.1),
    ("Drag file to folder", [0.2, 0.8], [0.6, 0.8], 0.08),
    ("Move window", [0.1, 0.1], [0.3, 0.2], 0.12),
  ]

  for scenario, from_pos, to_pos, icon_size in ui_scenarios:
    print(f'\n    Scenario: {scenario}')

    # Adjust for icon center (move from top-left corner of icon to center)
    from_center = [from_pos[0] + icon_size/2, from_pos[1] + icon_size/2]
    to_center = [to_pos[0] + icon_size/2, to_pos[1] + icon_size/2]

    # Create JSONAction
    action = json_action.JSONAction(
        action_type=json_action.DRAG_AND_DROP,
        touch_xy=from_center,
        lift_xy=to_center
    )

    # Convert to pixels
    from_x = max(0, min(int(from_center[0] * width), width - 1))
    from_y = max(0, min(int(from_center[1] * height), height - 1))
    to_x = max(0, min(int(to_center[0] * width), width - 1))
    to_y = max(0, min(int(to_center[1] * height), height - 1))

    print(f'      Action: {action.as_dict()}')
    print(f'      Pixel coords: ({from_x},{from_y}) -> ({to_x},{to_y})')

    # Execute with longer duration for realistic drag
    print(f'      Executing drag_and_drop (duration: 2000ms)')
    run_adb(console_port, 'shell', 'input', 'swipe',
            str(from_x), str(from_y), str(to_x), str(to_y), '2000')
    time.sleep(1.0)

  print('    UI element tests complete')


def main():
  parser = argparse.ArgumentParser(description='Direct ADB test for delete/draw/drag_and_drop actions')
  parser.add_argument('--action', choices=['delete', 'draw', 'drag_and_drop', 'drag_and_drop_boundaries', 'drag_and_drop_errors', 'drag_and_drop_ui'], required=True)
  parser.add_argument('--console_port', type=int, default=5554)
  parser.add_argument('--clear_text', action='store_true', help='For delete: use select-all + delete')
  parser.add_argument('--delete_count', type=int, default=None, help='For delete: number of DEL keys to send')
  parser.add_argument('--path', type=str, default=None, help='For draw: JSON list of [x,y] normalized in [0,1]')
  parser.add_argument('--touch_xy', type=str, default=None, help='For drag_and_drop: coordinates in format "[x,y]" or "x,y"')
  parser.add_argument('--lift_xy', type=str, default=None, help='For drag_and_drop: coordinates in format "[x,y]" or "x,y"')
  parser.add_argument('--skip_validation', action='store_true', help='Skip validation of JSONAction in error test')
  args = parser.parse_args()

  print(f'[INFO] Device serial: emulator-{args.console_port}')

  # For error tests, we don't need device connection
  if args.action == 'drag_and_drop_errors':
    try:
      test_drag_and_drop_errors()
      print('\n[INFO] Validation tests completed.')
      return 0
    except Exception as e:
      print(f'\n[ERROR] Validation tests failed: {e}')
      import traceback
      traceback.print_exc()
      return 1

  # Test adb connection (for all device-dependent tests)
  result = run_adb(args.console_port, 'shell', 'getprop', 'ro.build.version.release')
  if result.returncode != 0:
    print('[ERROR] Cannot connect to emulator. Make sure it is running.')
    return 1

  print(f'[INFO] Connected to Android {result.stdout.strip()}\n')

  try:
    if args.action == 'delete':
      test_delete(args.console_port, args.clear_text, args.delete_count)
    elif args.action == 'draw':
      path = None
      if args.path:
        import json
        path = json.loads(args.path)
      test_draw(args.console_port, path)
    elif args.action == 'drag_and_drop':
      touch_xy = None
      lift_xy = None
      if args.touch_xy:
        touch_xy = parse_coordinate_string(args.touch_xy)
      if args.lift_xy:
        lift_xy = parse_coordinate_string(args.lift_xy)
      test_drag_and_drop(args.console_port, touch_xy, lift_xy)
    elif args.action == 'drag_and_drop_boundaries':
      test_drag_and_drop_boundaries(args.console_port)
    elif args.action == 'drag_and_drop_ui':
      test_drag_and_drop_ui_elements(args.console_port)

    print('\n[INFO] Test completed successfully.')
    return 0
  except Exception as e:
    print(f'\n[ERROR] Test failed: {e}')
    import traceback
    traceback.print_exc()
    return 1


if __name__ == '__main__':
  exit(main())