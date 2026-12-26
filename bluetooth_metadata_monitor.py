#!/usr/bin/env python3
"""Bluetooth LE nearby-device metadata monitor.

This initial version only records public scan metadata from a supplied
platform adapter: name, address, RSSI, last-seen time, and observation count.
It does not capture keystrokes, decrypted traffic, or application payloads.

A live platform scanner is not connected to this terminal monitor yet. Use
``windows_bluetooth_gui.py`` for live BLE scanning, or ``--demo`` to view
synthetic sample data.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, Optional

ADDRESS_RE = re.compile(r"^(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
TITLE = "Bluetooth metadata monitor — Ctrl+C to stop"
DEMO_LABEL = "DEMO: sintetik ma'lumot, haqiqiy skaner emas"


@dataclass
class Observation:
    address: str
    name: str
    rssi: Optional[int]
    last_seen: float
    count: int = 1


def is_valid_address(address: str) -> bool:
    return bool(ADDRESS_RE.match(address.strip()))


def normalize_address(address: str) -> str:
    return address.strip().upper().replace("-", ":")


def demo_observations() -> Iterable[Observation]:
    """Generate placeholder records; these are synthetic and not real scan results."""
    yield Observation("AA:BB:CC:DD:EE:FF", "Development device", -62, time.time())


def now_text(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")


def monitor(
    stop_after: Optional[float],
    scan: Callable[[], Iterable[Observation]],
    mode_label: str,
) -> None:
    started = time.monotonic()
    records: dict[str, Observation] = {}

    print(f"{TITLE}  [{mode_label}]", flush=True)
    print("ADDRESS             RSSI  NAME                  LAST SEEN  COUNT", flush=True)

    try:
        while True:
            for item in scan():
                address = normalize_address(item.address)
                if not is_valid_address(address):
                    continue
                previous = records.get(address)
                if previous:
                    previous.name = item.name or previous.name
                    previous.rssi = item.rssi
                    previous.last_seen = time.time()
                    previous.count += 1
                else:
                    item.address = address
                    records[address] = item

            print("\033[H\033[2J", end="")
            print(f"{TITLE}  [{mode_label}]", flush=True)
            print("ADDRESS             RSSI  NAME                  LAST SEEN  COUNT", flush=True)
            for address, item in sorted(records.items(), key=lambda pair: pair[1].count, reverse=True):
                rssi = str(item.rssi) if item.rssi is not None else "?"
                print(f"{address:<19} {rssi:>4}  {item.name[:20]:<20} {now_text(item.last_seen):<10} {item.count}", flush=True)

            if stop_after is not None and time.monotonic() - started >= stop_after:
                return
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Observe nearby Bluetooth metadata")
    parser.add_argument("--demo", action="store_true", help="Show the monitor with synthetic sample data")
    parser.add_argument("--seconds", type=float, help="Stop after this many seconds")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.demo:
        print(
            "Xato: bu terminal monitorda haqiqiy BLE skaner hali ulanmagan. "
            "Jonli skanerlash uchun windows_bluetooth_gui.py dan foydalaning, "
            "sinov uchun esa --demo bilan ishga tushiring.",
            file=sys.stderr,
        )
        return 2
    monitor(args.seconds, demo_observations, mode_label=DEMO_LABEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
