#!/usr/bin/env python3
"""List paired Bluetooth devices and selected metadata via BlueZ bluetoothctl.

This utility does not scan radio traffic or read keyboard input.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Sequence

ADDRESS_RE = re.compile(r"(?i)(?:[0-9a-f]{2}:){5}[0-9a-f]{2}")
DISPLAY_FIELDS = ("Name:", "Alias:", "Paired:", "Bonded:", "Trusted:", "Blocked:", "Connected:", "UUID:")


@dataclass(frozen=True)
class Device:
    address: str
    name: str


def parse_devices(output: str) -> list[Device]:
    """Parse bluetoothctl device-list output, ignoring lines without addresses."""
    devices: list[Device] = []
    seen: set[str] = set()
    for line in output.splitlines():
        match = ADDRESS_RE.search(line)
        if not match:
            continue
        address = match.group().upper()
        if address in seen:
            continue
        seen.add(address)
        name = line[match.end():].strip() or "(nomi ko'rsatilmagan)"
        devices.append(Device(address, name))
    return devices


def _run(command: Sequence[str], timeout: float = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)


def list_paired_devices() -> list[Device]:
    """Get paired devices; try the legacy command if the modern one is unsupported."""
    modern = _run(["bluetoothctl", "devices", "Paired"])
    devices = parse_devices(modern.stdout)
    if modern.returncode == 0 and devices:
        return devices
    if modern.returncode == 0 and not modern.stderr.strip():
        # A successful empty result means there are no paired devices.
        return []

    legacy = _run(["bluetoothctl", "paired-devices"])
    if legacy.returncode == 0:
        return parse_devices(legacy.stdout)
    details = (legacy.stderr or legacy.stdout or modern.stderr or modern.stdout).strip()
    raise RuntimeError(details or "bluetoothctl qurilma ro'yxatini bera olmadi")


def get_device_info(address: str) -> list[str]:
    result = _run(["bluetoothctl", "info", address])
    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        return [f"Ma'lumotni olish imkoni bo'lmadi{': ' + details if details else '.'}"]
    return [line.strip() for line in result.stdout.splitlines()
            if line.strip().startswith(DISPLAY_FIELDS)]


def main() -> int:
    if shutil.which("bluetoothctl") is None:
        print("Xato: bluetoothctl topilmadi. Linux’da BlueZ o‘rnatilganini tekshiring.", file=sys.stderr)
        return 2
    try:
        devices = list_paired_devices()
    except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
        print(f"Bluetooth ma'lumotini olib bo'lmadi: {exc}", file=sys.stderr)
        return 1

    if not devices:
        print("Juftlangan Bluetooth qurilmalari topilmadi.")
        return 0

    for device in devices:
        print(f"\n{device.name} [{device.address}]")
        fields = get_device_info(device.address)
        print("\n".join(fields) if fields else "Qo‘shimcha metama’lumot mavjud emas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
