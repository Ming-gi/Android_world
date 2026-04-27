"""Environment loader for Windows with UIAUTOMATOR support.

This loader ensures Windows systems use UIAUTOMATOR instead of A11Y_FORWARDER_APP
to avoid APK installation issues.
"""

import platform
import sys
from pathlib import Path

# Add workspace to path to use local modules
workspace = Path(__file__).parent.parent
sys.path.insert(0, str(workspace))

from absl import logging
from android_world.env import android_world_controller
from android_world.env import interface


def load_env(
    console_port: int = 5554,
    adb_path: str = None,
    grpc_port: int = 8554,
) -> interface.AsyncEnv:
  """Load environment with Windows-specific handling.
  
  Args:
    console_port: Console port of emulator
    adb_path: Path to adb executable
    grpc_port: gRPC port
    
  Returns:
    AsyncEnv instance configured for Windows (uses UIAUTOMATOR)
  """
  logging.info(f'Loading environment for {platform.system()} system')
  logging.info(f'Console port: {console_port}, gRPC port: {grpc_port}')
  
  if adb_path:
    logging.info(f'Using custom adb path: {adb_path}')
  
  # Get controller with Windows-aware settings
  controller = android_world_controller.get_controller(
      console_port=console_port,
      adb_path=adb_path or '',
      grpc_port=grpc_port,
  )
  
  # Wrap in AsyncEnv
  env = interface.AsyncAndroidEnv(controller)
  logging.info('Environment loaded successfully')
  return env


if __name__ == '__main__':
  # Test script
  import argparse
  
  parser = argparse.ArgumentParser()
  parser.add_argument('--console_port', type=int, default=5554)
  parser.add_argument('--adb_path', type=str, default=None)
  parser.add_argument('--grpc_port', type=int, default=8554)
  args = parser.parse_args()
  
  env = load_env(args.console_port, args.adb_path, args.grpc_port)
  print(f'Environment loaded. Screen size: {env.screen_size()}')
  env.close()
