"""Windows-friendly GUI for nearby Bluetooth LE advertisement metadata.

Uses the OS Bluetooth APIs through Bleak. It does not connect to devices,
read GATT characteristics, capture input, or inspect packet payloads.
"""

from __future__ import annotations

import asyncio
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
from typing import Any

try:
    from bleak import BleakScanner
except ImportError:
    BleakScanner = None  # type: ignore[assignment,misc]


class BluetoothMonitorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Bluetooth LE qurilmalar kuzatuvchisi")
        self.root.geometry("820x500")
        self.root.minsize(650, 360)
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.records: dict[str, dict[str, Any]] = {}

        header = ttk.Frame(root, padding=(12, 12, 12, 6))
        header.pack(fill="x")
        ttk.Label(header, text="Yaqin atrofdagi Bluetooth LE qurilmalari",
                  font=("Segoe UI", 14, "bold")).pack(side="left")

        actions = ttk.Frame(root, padding=(12, 4))
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="Skanerlashni boshlash", command=self.start_scan)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="To‘xtatish", command=self.stop_scan, state="disabled")
        self.stop_button.pack(side="left", padx=(8, 0))
        self.status = tk.StringVar(value="Tayyor. Skanerlashni boshlash uchun tugmani bosing.")
        ttk.Label(actions, textvariable=self.status).pack(side="left", padx=12)

        table_frame = ttk.Frame(root, padding=(12, 6, 12, 4))
        table_frame.pack(fill="both", expand=True)
        columns = ("address", "name", "rssi", "last_seen", "count")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings")
        headings = {
            "address": ("Manzil", 170), "name": ("Nomi", 260), "rssi": ("RSSI (dBm)", 95),
            "last_seen": ("Oxirgi ko‘rildi", 130), "count": ("Kuzatuv", 90),
        }
        for column, (title, width) in headings.items():
            self.table.heading(column, text=title)
            self.table.column(column, width=width, anchor="w" if column in ("address", "name") else "center")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        footer = ttk.Label(
            root,
            text="Faqat BLE reklama metama’lumotlari: ulanish, tugma bosishlari va trafik mazmuni o‘qilmaydi. Qurilmalar ruxsati bor muhitda skanerlang.",
            wraplength=780, padding=(12, 8),
        )
        footer.pack(fill="x")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(150, self.process_events)

    def start_scan(self) -> None:
        if BleakScanner is None:
            messagebox.showerror(
                "Kerakli kutubxona topilmadi",
                "Bleak o‘rnatilmagan. PowerShell’da: python -m pip install -r requirements.txt",
            )
            return
        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set("BLE qurilmalar qidirilmoqda…")
        self.worker = threading.Thread(target=self.scan_worker, daemon=True)
        self.worker.start()

    def stop_scan(self) -> None:
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self.status.set("Skanerlash to‘xtatilmoqda…")

    def scan_worker(self) -> None:
        async def run_scan() -> None:
            def detected(device: Any, advertisement: Any) -> None:
                address = getattr(device, "address", "") or ""
                name = (getattr(advertisement, "local_name", None)
                        or getattr(device, "name", None) or "(nomi yo‘q)")
                self.events.put(("device", {
                    "address": address,
                    "name": name,
                    "rssi": getattr(advertisement, "rssi", getattr(device, "rssi", None)),
                    "seen": time.time(),
                }))

            scanner = BleakScanner(detection_callback=detected)
            try:
                await scanner.start()
                while not self.stop_event.is_set():
                    await asyncio.sleep(0.2)
            finally:
                await scanner.stop()

        try:
            asyncio.run(run_scan())
            self.events.put(("status", "Skanerlash to‘xtadi."))
        except Exception as exc:  # OS Bluetooth/permission errors vary by platform.
            self.events.put(("error", str(exc)))
        finally:
            self.events.put(("done", None))

    def process_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "device":
                    self.update_device(value)
                elif kind == "status":
                    self.status.set(value)
                elif kind == "error":
                    self.status.set("Skanerlashda xatolik yuz berdi.")
                    messagebox.showerror("Bluetooth skanerlash xatosi", value)
                elif kind == "done":
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(150, self.process_events)

    def update_device(self, item: dict[str, Any]) -> None:
        address = item["address"] or "(manzil mavjud emas)"
        old = self.records.get(address)
        record = {
            "address": address,
            "name": item["name"] or (old["name"] if old else "(nomi yo‘q)"),
            "rssi": item["rssi"],
            "seen": item["seen"],
            "count": old["count"] + 1 if old else 1,
        }
        self.records[address] = record
        values = (
            record["address"], record["name"],
            record["rssi"] if record["rssi"] is not None else "—",
            datetime.fromtimestamp(record["seen"]).strftime("%H:%M:%S"), record["count"],
        )
        if self.table.exists(address):
            self.table.item(address, values=values)
        else:
            self.table.insert("", "end", iid=address, values=values)

    def close(self) -> None:
        self.stop_event.set()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    BluetoothMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
