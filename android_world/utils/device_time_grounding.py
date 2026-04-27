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

"""
Device-level temporal grounding via ADB.

This module implements runtime grounding for temporal UI tokens by obtaining
device-level system time via ADB, ensuring alignment between UI semantics
and actual device state.

Key advantages:
- Read real device time (instead of host machine time)
- Support weekday information
- Cache mechanism to avoid frequent ADB calls
- Integrates with Temporal Normalizer
"""

import datetime
import subprocess
from typing import Optional, Tuple

from absl import logging


class DeviceTimeCache:
  """
  Cache device time to avoid frequent ADB calls (performance optimization).

  Typical usage:
  - Read once at episode initialization
  - Or once per step
  - Avoid calling on every UI element
  """

  def __init__(self):
    """Initialize empty cache."""
    self._cached_date: Optional[str] = None
    self._cached_datetime: Optional[datetime.datetime] = None

  def get_device_date(self, force_refresh: bool = False) -> str:
    """
    Get device date in YYYY-MM-DD format.

    Args:
      force_refresh: If True, bypass cache and fetch again.

    Returns:
      Date string in format YYYY-MM-DD.
    """

    if self._cached_date is not None and not force_refresh:
      return self._cached_date

    result = subprocess.run(
        ["adb", "shell", "date '+%Y-%m-%d'"],
        capture_output=True,
        text=True,
        timeout=5,
    )

    if result.returncode != 0:
      error_message = (
          "Failed to get device date from adb. "
          f"stderr={result.stderr.strip()}"
      )
      logging.error(error_message)
      raise RuntimeError(error_message)

    self._cached_date = result.stdout.strip()

    return self._cached_date

  def get_device_datetime(self, force_refresh: bool = False) -> Tuple[str, int]:
    """
    Get device date and weekday.

    Args:
      force_refresh: If True, bypass cache and fetch again.

    Returns:
      Tuple (date_str, weekday)

      - date_str: YYYY-MM-DD
      - weekday: 1=Mon ... 7=Sun (ISO 8601)
    """

    if self._cached_datetime is not None and not force_refresh:
      date_str = self._cached_datetime.strftime("%Y-%m-%d")
      weekday = self._cached_datetime.isoweekday()
      return date_str, weekday

    result = subprocess.run(
        ["adb", "shell", "date '+%Y-%m-%d %u'"],
        capture_output=True,
        text=True,
        timeout=5,
    )

    if result.returncode != 0:
      error_message = (
          "Failed to get device datetime from adb. "
          f"stderr={result.stderr.strip()}"
      )
      logging.error(error_message)
      raise RuntimeError(error_message)

    output = result.stdout.strip()
    parts = output.split()

    if len(parts) != 2:
      raise RuntimeError(f"Unexpected adb date output: {output}")

    date_str, weekday_str = parts

    self._cached_datetime = datetime.datetime.strptime(date_str, "%Y-%m-%d")

    return date_str, int(weekday_str)

  def clear_cache(self) -> None:
    """Clear cached time (call at new episode start)."""
    self._cached_date = None
    self._cached_datetime = None


# Global cache instance
_global_cache = DeviceTimeCache()


def get_device_date() -> str:
  """Convenience function: get device date."""
  return _global_cache.get_device_date()


def get_device_datetime() -> Tuple[str, int]:
  """Convenience function: get device date and weekday."""
  return _global_cache.get_device_datetime()


def refresh_device_time() -> None:
  """Refresh device time cache."""
  _global_cache.clear_cache()


class TemporalNormalizer:
  """
  Normalize relative temporal expressions to absolute dates.

  Example:
      normalizer = TemporalNormalizer()

      normalizer.normalize("today")
      normalizer.normalize("tomorrow")
      normalizer.normalize("next Friday")
  """

  def __init__(self, cache: Optional[DeviceTimeCache] = None):
    self.cache = cache or _global_cache

  def normalize(self, temporal_label: str) -> str:
    """
    Convert temporal expression to YYYY-MM-DD.

    Supported examples:
      today
      tomorrow
      yesterday
      next Monday
      last Friday
      next week
    """

    date_str, _ = self.cache.get_device_datetime()
    today = datetime.datetime.strptime(date_str, "%Y-%m-%d")

    label = temporal_label.lower().strip()

    if label == "today":
      return today.strftime("%Y-%m-%d")

    if label == "tomorrow":
      return (today + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    if label == "yesterday":
      return (today - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    weekday_names = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    if label.startswith("next"):
      day_name = label.replace("next", "").strip()

      if day_name in weekday_names:
        target = weekday_names[day_name]
        current = today.weekday()

        days_ahead = (target - current) % 7
        if days_ahead == 0:
          days_ahead = 7

        target_date = today + datetime.timedelta(days=days_ahead)
        return target_date.strftime("%Y-%m-%d")

    if label.startswith("last"):
      day_name = label.replace("last", "").strip()

      if day_name in weekday_names:
        target = weekday_names[day_name]
        current = today.weekday()

        days_back = (current - target) % 7
        if days_back == 0:
          days_back = 7

        target_date = today - datetime.timedelta(days=days_back)
        return target_date.strftime("%Y-%m-%d")

    if label == "next week":
      return (today + datetime.timedelta(weeks=1)).strftime("%Y-%m-%d")

    if label == "last week":
      return (today - datetime.timedelta(weeks=1)).strftime("%Y-%m-%d")

    logging.warning(f"Cannot normalize temporal label: {temporal_label}")
    return label

  def normalize_with_weekday(self, temporal_label: str) -> Tuple[str, int]:
    """
    Return normalized date and weekday.

    Returns:
      (date_str, weekday)
    """

    normalized_date = self.normalize(temporal_label)

    try:
      dt = datetime.datetime.strptime(normalized_date, "%Y-%m-%d")
      return normalized_date, dt.isoweekday()

    except ValueError:
      return normalized_date, self.cache.get_device_datetime()[1]


def verify_device_timezone() -> str:
  """
  Check device timezone via ADB.

  Returns:
    Timezone string (e.g., Asia/Singapore)
  """

  result = subprocess.run(
      ["adb", "shell", "getprop persist.sys.timezone"],
      capture_output=True,
      text=True,
      timeout=5,
  )

  if result.returncode == 0:
    timezone = result.stdout.strip()
    logging.info(f"Device timezone: {timezone}")
    return timezone

  logging.error("Failed to get device timezone")
  return "unknown"