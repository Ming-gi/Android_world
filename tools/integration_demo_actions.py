"""Integration demo: send delete/draw JSONAction to a live AsyncEnv.

Usage examples:
  python tools/integration_demo_actions.py --action delete --index 15 --clear_text True
  python tools/integration_demo_actions.py --action delete --index 15 --delete_count 3
  python tools/integration_demo_actions.py --action draw

The script loads an Android env via env_launcher.load_and_setup_env and calls
`env.execute_action(JSONAction(...))`. Adjust `--console_port` and `--adb_path`
as needed for your setup.
"""

import argparse
import json
import time
import shutil
import sys
from pathlib import Path

# Add workspace to path to use local modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from android_world.env import json_action
from tools import env_loader_windows


def main():
  parser = argparse.ArgumentParser(description='Integration demo for delete/draw actions')
  parser.add_argument('--action', choices=['delete', 'draw'], required=True)
  parser.add_argument('--console_port', type=int, default=5554)
  parser.add_argument('--adb_path', type=str, default=None)
  parser.add_argument('--index', type=int, default=None)
  parser.add_argument('--x', type=float, default=None)
  parser.add_argument('--y', type=float, default=None)
  parser.add_argument('--delete_count', type=str, default=None)
  parser.add_argument('--clear_text', action='store_true')
  parser.add_argument('--path', type=str, default=None, help='JSON list of [x,y] points normalized in [0,1]')
  args = parser.parse_args()

  adb_path = args.adb_path
  if adb_path is None:
    adb_path = shutil.which('adb') or 'adb'

  print(f'[INFO] Loading environment with Windows UIAUTOMATOR support...')
  env = env_loader_windows.load_env(
      console_port=args.console_port,
      adb_path=adb_path,
  )

  try:
    if args.action == 'delete':
      action_dict = {'action_type': 'delete'}
      if args.index is not None:
        action_dict['index'] = args.index
      if args.x is not None and args.y is not None:
        action_dict['x'] = args.x
        action_dict['y'] = args.y
      if args.delete_count is not None:
        # allow 'all' or numeric
        try:
          action_dict['delete_count'] = int(args.delete_count)
        except Exception:
          action_dict['delete_count'] = args.delete_count
      if args.clear_text:
        action_dict['clear_text'] = True

      action = json_action.JSONAction(**action_dict)
      print('Sending delete action:', action.as_dict())
      env.execute_action(action)
      # give time for UI to update
      time.sleep(1.0)
      state = env.get_state(wait_to_stabilize=True)
      print('Got state after delete. UI elements:', len(state.ui_elements))

    elif args.action == 'draw':
      if args.path:
        pts = json.loads(args.path)
      else:
        # default simple stroke
        pts = [[0.3, 0.3], [0.7, 0.7]]
      action = json_action.JSONAction(action_type='draw', path=pts)
      print('Sending draw action with path:', pts)
      env.execute_action(action)
      time.sleep(1.0)
      state = env.get_state(wait_to_stabilize=True)
      print('Got state after draw. UI elements:', len(state.ui_elements))

  finally:
    try:
      env.close()
    except Exception:
      pass


if __name__ == '__main__':
  main()
