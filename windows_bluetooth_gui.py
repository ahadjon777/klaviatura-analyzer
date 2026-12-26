"""Windows-friendly GUI for nearby Bluetooth LE advertisement metadata.

Uses the OS Bluetooth APIs through Bleak. It does not connect to devices,
read GATT characteristics, capture input, or inspect packet payloads.
"""

from __future__ import annotations

import asyncio
import csv
import queue
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import Any, Optional

try:
    from bleak import BleakScanner
except ImportError:
    BleakScanner = None  # type: ignore[assignment,misc]

from ble_metadata import (
    DEFAULT_PATH_LOSS_N,
    DEFAULT_RSSI_AT_1M,
    EXPORT_FIELDS,
    RssiWindow,
    display_id,
    estimate_distance,
    export_row,
    is_hid_device,
    new_salt,
)


class BluetoothMonitorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Bluetooth LE qurilmalar kuzatuvchisi")
        self.root.geometry("1000x540")
        self.root.minsize(760, 380)
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.after_id: Optional[str] = None
        # Keyed by the raw address (kept in memory only for this session).
        self.records: dict[str, dict[str, Any]] = {}
        self.salt = new_salt()
        self.show_real = tk.BooleanVar(value=False)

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
        self.export_button = ttk.Button(actions, text="CSV ga saqlash", command=self.export_csv)
        self.export_button.pack(side="left", padx=(8, 0))
        ttk.Checkbutton(actions, text="Haqiqiy manzilni ko‘rsatish (sessiya ichida)",
                        variable=self.show_real, command=self.refresh_table).pack(side="left", padx=(12, 0))
        self.status = tk.StringVar(value="Tayyor. Skanerlashni boshlash uchun tugmani bosing.")
        ttk.Label(actions, textvariable=self.status).pack(side="left", padx=12)

        table_frame = ttk.Frame(root, padding=(12, 6, 12, 4))
        table_frame.pack(fill="both", expand=True)
        columns = ("address", "name", "hid", "rssi", "median", "distance", "last_seen", "count")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings")
        headings = {
            "address": ("Identifikator", 150), "name": ("Nomi", 200), "hid": ("HID", 60),
            "rssi": ("RSSI (dBm)", 85), "median": ("Mediana RSSI", 100),
            "distance": ("Masofa, m (taxm.)", 120), "last_seen": ("Oxirgi ko‘rildi", 110),
            "count": ("Kuzatuv", 80),
        }
        for column, (title, width) in headings.items():
            self.table.heading(column, text=title)
            self.table.column(column, width=width,
                              anchor="w" if column in ("address", "name") else "center")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        footer = ttk.Label(
            root,
            text=("Faqat BLE reklama metama’lumotlari: ulanish, tugma bosishlari va trafik mazmuni o‘qilmaydi. "
                  "Masofa taxminiy va kalibrlashni talab qiladi. CSV da qurilma nomlari yozilmaydi. "
                  "Qurilmalar ruxsati bor muhitda skanerlang."),
            wraplength=960, padding=(12, 8),
        )
        footer.pack(fill="x")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.after_id = self.root.after(150, self.process_events)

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
                    "hid": is_hid_device(getattr(advertisement, "service_uuids", None)),
                    "seen": time.time(),
                }))

            scanner = BleakScanner(detection_callback=detected)
            await scanner.start()
            try:
                while not self.stop_event.is_set():
                    await asyncio.sleep(0.2)
            finally:
                # A failing stop() must not hide the original scan error.
                try:
                    await scanner.stop()
                except Exception:
                    pass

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
        self.after_id = self.root.after(150, self.process_events)

    def update_device(self, item: dict[str, Any]) -> None:
        address = item["address"] or "(manzil mavjud emas)"
        old = self.records.get(address)
        window = old["window"] if old else RssiWindow()
        window.add(item["rssi"])
        self.records[address] = {
            "name": item["name"] or (old["name"] if old else "(nomi yo‘q)"),
            "hid": item["hid"] or (old["hid"] if old else False),
            "rssi": item["rssi"],
            "window": window,
            "seen": item["seen"],
            "count": old["count"] + 1 if old else 1,
        }
        self.refresh_row(address)

    def _values(self, address: str, record: dict[str, Any]) -> tuple[Any, ...]:
        window: RssiWindow = record["window"]
        median = window.median()
        distance = estimate_distance(window.values(), DEFAULT_RSSI_AT_1M, DEFAULT_PATH_LOSS_N)
        return (
            display_id(address, self.salt, self.show_real.get()),
            record["name"],
            "HID" if record["hid"] else "—",
            record["rssi"] if record["rssi"] is not None else "—",
            f"{median:.1f}" if median is not None else "—",
            f"{distance:.2f}" if distance is not None else "—",
            datetime.fromtimestamp(record["seen"]).strftime("%H:%M:%S"),
            record["count"],
        )

    def refresh_row(self, address: str) -> None:
        values = self._values(address, self.records[address])
        if self.table.exists(address):
            self.table.item(address, values=values)
        else:
            self.table.insert("", "end", iid=address, values=values)

    def refresh_table(self) -> None:
        for address, record in self.records.items():
            self.refresh_row(address)

    def export_csv(self) -> None:
        if not self.records:
            messagebox.showinfo("CSV", "Saqlash uchun ma’lumot yo‘q.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV fayl", "*.csv")],
            initialfile="ble_metadata.csv",
        )
        if not path:
            return
        when = datetime.now()
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=EXPORT_FIELDS)
            writer.writeheader()
            for address, record in self.records.items():
                writer.writerow(export_row(
                    address, record["hid"], record["rssi"], record["window"],
                    self.salt, self.show_real.get(), when=when,
                ))
        self.status.set(f"Saqlandi: {len(self.records)} qurilma.")

    def close(self) -> None:
        self.stop_event.set()
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    BluetoothMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
