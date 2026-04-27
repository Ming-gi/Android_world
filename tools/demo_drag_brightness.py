"""
Demo: How to drag brightness slider to maximum value

This script demonstrates the correct way to use drag_and_drop action
for brightness slider interaction, addressing the parameter errors
seen in android_world/env/actuation.py integration.

Usage:
  python tools/demo_drag_brightness.py --console_port 5554
  python tools/demo_drag_brightness.py --console_port 5554 --brightness 1.0  # Max brightness
  python tools/demo_drag_brightness.py --console_port 5554 --brightness 0.0  # Min brightness
  python tools/demo_drag_brightness.py --console_port 5554 --screenshot_before --screenshot_after
"""

import argparse
import subprocess
import time
import json

# Add workspace to path
import sys
sys.path.insert(0, '.')

from android_world.env import json_action
from android_world.env import representation_utils
from android_world.env import android_world_controller


def get_screen_elements_and_size(emulator_serial: str):
    """Get UI elements and screen size (simulated for demo purposes)."""
    # This is a simplified demo - in real code this would be:
    # env = android_world_controller.AndroidWorldController()
    # ui_elements = env.get_ui_elements()

    # For demo purposes, simulate typical SeekBar brightness control
    elements = [
        """UIElement(
            text='',
            content_description='Display brightness',
            class_name='android.widget.SeekBar',
            package_name='com.android.systemui',
            bbox_pixels=BBox(x_min=42, y_min=149, x_max=1038, y_max=275)
        )""",
        # ... other elements
    ]

    # Typical Android phone screen
    screen_size = (1080, 2400)

    return screen_size  # Return tuple of (width, height)


def analyze_brightness_seekbar(resolution: tuple):
    """Analyze where to drag brightness slider given screen resolution."""
    width, height = resolution

    # Typical brightness slider position in Quick Settings
    # SeekBar usually spans across most of the width
    seekbar_y_start = int(height * 0.25)  # Around 25% down from top
    seekbar_y_end = int(height * 0.30)   # About 5% of screen height

    # Start X position (left edge of slider)
    slider_left_x = int(width * 0.05)    # 5% from left
    slider_right_x = int(width * 0.95)   # 5% from right

    # Y position (vertical center of slider)
    slider_center_y = (seekbar_y_start + seekbar_y_end) // 2

    print(f"    Screen resolution: {width}x{height}")
    print(f"    Estimated SeekBar bounds:")
    print(f"    - Horizontal: {slider_left_x} to {slider_right_x}")
    print(f"    - Vertical: {seekbar_y_start} to {seekbar_y_end}")
    print(f"    - Center Y: {slider_center_y}")

    return slider_left_x, slider_right_x, slider_center_y


def create_drag_brightness_action(
    resolution: tuple,
    target_brightness: float = 1.0  # 0.0 (min) to 1.0 (max)
):
    """Create correct JSONAction for dragging brightness to target value."""

    # Validate brightness value
    if not 0.0 <= target_brightness <= 1.0:
        raise ValueError(f"Brightness must be between 0.0 and 1.0, got {target_brightness}")

    # Analyze slider geometry
    slider_left_x, slider_right_x, slider_center_y = analyze_brightness_seekbar(resolution)

    # Calculate start and end positions based on current and target brightness
    # Assuming current brightness is somewhere in the middle (start from 0.5)
    current_brightness = 0.5

    # Handle different scenarios:
    if target_brightness >= current_brightness:
        # Brighten the screen: drag from left to calculated right position
        touch_x = slider_left_x
        lift_x = int(slider_left_x + (slider_right_x - slider_left_x) * target_brightness)
    else:
        # Dim the screen: drag from right to calculated left position
        touch_x = slider_right_x
        lift_x = int(slider_left_x + (slider_right_x - slider_left_x) * target_brightness)

    # Same Y coordinate for both touches
    touch_y = lift_y = slider_center_y

    # Create the action using the CORRECT parameter names
    action = json_action.JSONAction(
        action_type=json_action.DRAG_AND_DROP,
        touch_xy=[touch_x, touch_y],      # START coordinates
        lift_xy=[lift_x, lift_y]          # END coordinates
    )

    print(f"\n>>> Creating brightness drag action:")
    print(f"    Target brightness: {int(target_brightness * 100)}%")
    print(f"    Drag coordinates:")
    print(f"    - Start (touch_xy): [{touch_x}, {touch_y}]")
    print(f"    - End (lift_xy): [{lift_x}, {lift_y}]")
    print(f"    - JSONAction: {action.as_dict()}")

    return action


def demonstrate_fill_column_coordinates():
    """Show how to fill brightness column coordinates."""
    print('\n>>> Filling seekbar column coordinates manually')

    # Example for current URL prompt elements (step 7)
    # SeekBar index 5 has BBox(x_min=42, y_min=149, x_max=1038, y_max=275)
    seekbar_bbox = {
        'x_min': 42, 'y_min': 149,
        'x_max': 1038, 'y_max': 275
    }

    # Calculate coordinates for different brightness levels
    brightness_levels = [0.0, 0.25, 0.5, 0.75, 1.0]

    for brightness in brightness_levels:
        # Calculate horizontal position
        drag_length = seekbar_bbox['x_max'] - seekbar_bbox['x_min']
        target_x = int(seekbar_bbox['x_min'] + brightness * drag_length)
        center_y = int((seekbar_bbox['y_min'] + seekbar_bbox['y_max']) / 2)

        print(f"    Brightness {int(brightness*100)}%:")
        print(f"    - From: [{seekbar_bbox['x_min']}, {center_y}]")
        print(f"    - To: [{target_x}, {center_y}]")


def main():
    parser = argparse.ArgumentParser(description='Demo: Drag brightness slider correctly')
    parser.add_argument('--console_port', type=int, default=5554, help='Emulator console port')
    parser.add_argument('--brightness', type=float, default=1.0, help='Target brightness (0.0-1.0)')
    parser.add_argument('--fill_coords', action='store_true', help='Show coordinate filling examples')
    args = parser.parse_args()

    print(f'>>> Brightness Slider Drag Demo')
    print(f'    Target device: emulator-{args.console_port}')

    if args.fill_coords:
        demonstrate_fill_column_coordinates()
        return 0

    # Get screen resolution
    resolution = get_screen_elements_and_size(f'emulator-{args.console_port}')

    try:
        # Create correct drag action
        action = create_drag_brightness_action(resolution, args.brightness)

        print(f'\n✅ SUCCESS: Generated valid JSONAction for brightness dragging')
        print(f'   Use these parameters in your agent:')
        print(f'   touch_xy: {action.touch_xy}')
        print(f'   lift_xy: {action.lift_xy}')

        return 0

    except Exception as e:
        print(f'\n❌ ERROR: {e}')
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())