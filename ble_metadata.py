"""Pure helpers for BLE advertisement metadata.

This module never touches the radio. It works only with fields that the
operating system already gives for an advertisement: advertised service
UUIDs, RSSI values, and timestamps. It does not parse HID reports, GATT
data, keystrokes, or payloads, and it never stores device names in exports.
"""

from __future__ import annotations

import hashlib
import os
import statistics
from collections import deque
from datetime import datetime
from typing import Iterable, Optional

HID_SERVICE_UUID = "00001812-0000-1000-8000-00805f9b34fb"  # standard Bluetooth HID service

# Path-loss model constants. They must be calibrated in the real room before any
# distance value is reported: RSSI at 1 m varies by device and by environment.
DEFAULT_RSSI_AT_1M = -59.0
DEFAULT_PATH_LOSS_N = 2.5
MEDIAN_WINDOW = 10


def normalize_uuid(value: str) -> str:
    text = str(value).strip().lower()
    if len(text) == 4:  # 16-bit short form, e.g. "1812"
        text = f"0000{text}-0000-1000-8000-00805f9b34fb"
    return text


def is_hid_device(service_uuids: Optional[Iterable[str]]) -> bool:
    """True if the advertisement lists the standard HID service."""
    if not service_uuids:
        return False
    return any(normalize_uuid(u) == HID_SERVICE_UUID for u in service_uuids)


def estimate_distance(
    rssi_values: Iterable[int],
    rssi_at_1m: float = DEFAULT_RSSI_AT_1M,
    path_loss_n: float = DEFAULT_PATH_LOSS_N,
) -> Optional[float]:
    """Rough distance in metres from the median RSSI (log-distance path-loss model)."""
    values = list(rssi_values)
    if not values or path_loss_n <= 0:
        return None
    median_rssi = statistics.median(values)
    return round(10 ** ((rssi_at_1m - median_rssi) / (10 * path_loss_n)), 2)


class RssiWindow:
    """Keeps the last MEDIAN_WINDOW RSSI readings of one device."""

    def __init__(self, size: int = MEDIAN_WINDOW) -> None:
        self._values: deque[int] = deque(maxlen=size)

    def add(self, rssi: Optional[int]) -> None:
        if rssi is not None:
            self._values.append(int(rssi))

    def values(self) -> list[int]:
        return list(self._values)

    def median(self) -> Optional[float]:
        return statistics.median(self._values) if self._values else None


def new_salt() -> bytes:
    """Per-session random salt. Hashes cannot be linked across sessions."""
    return os.urandom(16)


def pseudonymize(address: str, salt: bytes) -> str:
    digest = hashlib.sha256(salt + address.strip().upper().encode("utf-8")).hexdigest()
    return digest[:12]


def display_id(address: str, salt: bytes, show_real: bool) -> str:
    return address if show_real else pseudonymize(address, salt)


EXPORT_FIELDS = ("time", "device_id", "is_hid", "rssi", "median_rssi", "distance_m")


def export_row(
    address: str,
    is_hid: bool,
    rssi: Optional[int],
    window: RssiWindow,
    salt: bytes,
    show_real: bool,
    when: Optional[datetime] = None,
    rssi_at_1m: float = DEFAULT_RSSI_AT_1M,
    path_loss_n: float = DEFAULT_PATH_LOSS_N,
) -> dict[str, object]:
    """One CSV row. Device names are intentionally not part of the export."""
    when = when or datetime.now()
    return {
        "time": when.isoformat(timespec="seconds"),
        "device_id": display_id(address, salt, show_real),
        "is_hid": "yes" if is_hid else "no",
        "rssi": "" if rssi is None else rssi,
        "median_rssi": "" if window.median() is None else window.median(),
        "distance_m": estimate_distance(window.values(), rssi_at_1m, path_loss_n) or "",
    }
