"""Windows-friendly BLE metadata monitor with an instrument-style dashboard.

Live mode only displays metadata provided by the operating system. Demo mode
draws a synthetic spectrum and is not connected to a radio receiver.
"""

from __future__ import annotations

import asyncio
import math
import queue
import random
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Any

try:
    from bleak import BleakScanner
except ImportError:
    BleakScanner = None  # type: ignore[assignment,misc]


BG = "#080d11"
PANEL = "#10181d"
PANEL_ALT = "#131f24"
GRID = "#26383c"
TEXT = "#d6e2dc"
MUTED = "#81918d"
GREEN = "#9fe870"
CYAN = "#53d8d0"
ORANGE = "#ffb454"
RED = "#ff6d66"


class BluetoothMonitorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Klaviatura Analyzer | RF Monitor")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.records: dict[str, dict[str, Any]] = {}
        self.rssi_samples: list[tuple[float, int]] = []
        self.demo_mode = True
        self.phase = 0.0
        self.rng = random.Random(24)
        self.status_text = tk.StringVar(value="DEMO • sintetik spektr")
        self.mode_text = tk.StringVar(value="DEMO / SYNTHETIC")
        self.chart_title = tk.StringVar(value="2.4 GHz SPEKTR")
        self.chart_note = tk.StringVar(value="SINTETIK DEMO • real radio ma'lumoti emas")

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(150, self.process_events)
        self.root.after(250, self.animate)
        self.root.after(900, self.animate_waterfall)

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=BG, padx=24, pady=18)
        header.pack(fill="x")
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(
            brand, text="KA", bg=GREEN, fg=BG, font=("Segoe UI", 13, "bold"),
            width=4, height=2,
        ).pack(side="left", padx=(0, 14))
        titles = tk.Frame(brand, bg=BG)
        titles.pack(side="left")
        tk.Label(
            titles, text="KLAVIATURA ANALYZER", bg=BG, fg=TEXT,
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w")
        tk.Label(
            titles, text="2.4 GHz / BLE  •  RECEIVE-ONLY METADATA MONITOR",
            bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(3, 0))

        self.mode_badge = tk.Label(
            header, textvariable=self.mode_text, bg="#263d2b", fg=GREEN,
            font=("Segoe UI", 9, "bold"), padx=12, pady=8,
        )
        self.mode_badge.pack(side="right", pady=6)

        control = tk.Frame(self.root, bg=PANEL, padx=20, pady=12)
        control.pack(fill="x", padx=20, pady=(0, 16))
        self.start_button = self._button(
            control, "BLE SKANERLASHNI BOSHLASH", self.start_scan, GREEN, BG,
        )
        self.start_button.pack(side="left")
        self.stop_button = self._button(
            control, "TO'XTATISH", self.stop_scan, "#283338", TEXT,
        )
        self.stop_button.pack(side="left", padx=(9, 0))
        self.demo_button = self._button(
            control, "DEMO SPEKTR", self.toggle_demo, "#21352d", GREEN,
        )
        self.demo_button.pack(side="left", padx=(9, 0))
        self._button(
            control, "SECURITY PANEL", self.open_security_panel, "#21352d", CYAN,
        ).pack(side="left", padx=(9, 0))
        tk.Label(
            control, textvariable=self.status_text, bg=PANEL, fg=CYAN,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right", padx=(8, 0))

        content = tk.Frame(self.root, bg=BG, padx=20)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)
        chart_panel = tk.Frame(content, bg=PANEL, padx=14, pady=12)
        chart_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        chart_panel.grid_rowconfigure(1, weight=1)
        chart_panel.grid_columnconfigure(0, weight=1)
        chart_header = tk.Frame(chart_panel, bg=PANEL)
        chart_header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            chart_header, textvariable=self.chart_title, bg=PANEL, fg=TEXT,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")
        tk.Label(
            chart_header, textvariable=self.chart_note, bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(side="right")
        self.chart = tk.Canvas(
            chart_panel, bg="#080d10", highlightthickness=1,
            highlightbackground=GRID, height=340,
        )
        self.chart.grid(row=1, column=0, sticky="nsew")
        self.chart.bind("<Configure>", lambda _event: self.draw_chart())

        self.waterfall_panel = tk.Frame(content, bg=PANEL, padx=14, pady=10)
        self.waterfall_panel.grid(row=1, column=0, sticky="ew", padx=(0, 12), pady=(12, 0))
        self.waterfall_panel.grid_columnconfigure(0, weight=1)
        waterfall_header = tk.Frame(self.waterfall_panel, bg=PANEL)
        waterfall_header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        tk.Label(
            waterfall_header, text="WATERFALL / DEMO", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Label(
            waterfall_header, text="synthetic signal history", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(side="right")
        self.waterfall = tk.Canvas(
            self.waterfall_panel, bg="#080d10", height=74, highlightthickness=0,
        )
        self.waterfall.grid(row=1, column=0, sticky="ew")
        self.waterfall.bind("<Configure>", lambda _event: self.draw_waterfall())

        side = tk.Frame(content, bg=BG, width=260)
        side.grid(row=0, column=1, rowspan=2, sticky="nsew")
        side.grid_propagate(False)
        self._metric(side, "MODE", "BLE metadata", "OS-provided scan data", CYAN)
        self._metric(side, "FREQUENCY", "2.4 GHz band", "BLE: 2.402–2.480 GHz", GREEN)
        self.rssi_value = self._metric(side, "LATEST RSSI", "— dBm", "appears during live scan", ORANGE)
        self.device_value = self._metric(side, "DEVICES SEEN", "0", "unique visible devices", GREEN)

        note = tk.Frame(side, bg=PANEL, padx=13, pady=12)
        note.pack(fill="x", pady=(0, 12))
        tk.Label(
            note, text="LIVE MODE CHEGARASI", bg=PANEL, fg=ORANGE,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        tk.Label(
            note,
            text="Bluetooth OS API odatda radio kanal spektrini bermaydi. Live grafik RSSI vaqt qatoridir; u RF spektri emas.",
            bg=PANEL, fg=MUTED, justify="left", wraplength=225,
            font=("Segoe UI", 9), pady=8,
        ).pack(anchor="w")

        devices = tk.Frame(self.root, bg=PANEL, padx=14, pady=10)
        devices.pack(fill="both", expand=False, padx=20, pady=(14, 8))
        title_row = tk.Frame(devices, bg=PANEL)
        title_row.pack(fill="x", pady=(0, 7))
        tk.Label(
            title_row, text="KO'RINGAN QURILMALAR", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")
        tk.Label(
            title_row, text="faqat reklama metama'lumotlari • mazmun o'qilmaydi",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 8),
        ).pack(side="right")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "RF.Treeview", background="#0c1216", foreground=TEXT,
            fieldbackground="#0c1216", rowheight=25, borderwidth=0,
            font=("Segoe UI", 9),
        )
        style.configure(
            "RF.Treeview.Heading", background="#1a282d", foreground=GREEN,
            relief="flat", font=("Segoe UI", 8, "bold"),
        )
        style.map("RF.Treeview", background=[("selected", "#254135")])
        columns = ("name", "address", "rssi", "last_seen", "count")
        self.table = ttk.Treeview(
            devices, columns=columns, show="headings", height=5, style="RF.Treeview",
        )
        headings = {
            "name": ("NOMI", 270), "address": ("MANZIL (OS TAQDIM ETSA)", 230),
            "rssi": ("RSSI", 110), "last_seen": ("OXIRGI KUZATUV", 170),
            "count": ("SONI", 90),
        }
        for column, (title, width) in headings.items():
            self.table.heading(column, text=title)
            self.table.column(column, width=width, anchor="w" if column in ("name", "address") else "center")
        self.table.pack(fill="x")

        footer = tk.Label(
            self.root,
            text="Demo spektr sintetik. Live rejim: faqat OS ko'rsatadigan BLE reklama metadata va RSSI; ulanish, HID hisobotlari, tugmalar yoki payload olinmaydi.",
            bg=BG, fg=MUTED, font=("Segoe UI", 8), pady=6,
        )
        footer.pack(fill="x")
        self.stop_button.configure(state="disabled")

    @staticmethod
    def _button(parent: tk.Widget, text: str, command: Any, bg: str, fg: str) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=fg, activeforeground=BG, relief="flat",
            padx=13, pady=9, font=("Segoe UI", 8, "bold"), cursor="hand2",
        )

    @staticmethod
    def _metric(parent: tk.Widget, label: str, value: str, detail: str, color: str) -> tk.Label:
        card = tk.Frame(parent, bg=PANEL, padx=13, pady=11)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(
            card, text=label, bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w")
        value_label = tk.Label(
            card, text=value, bg=PANEL, fg=color,
            font=("Segoe UI", 15, "bold"),
        )
        value_label.pack(anchor="w", pady=(3, 1))
        tk.Label(
            card, text=detail, bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8), wraplength=220, justify="left",
        ).pack(anchor="w")
        return value_label

    def open_security_panel(self) -> None:
        panel = tk.Toplevel(self.root)
        panel.title("Security diagnostics | Klaviatura Analyzer")
        panel.configure(bg=BG)
        panel.geometry("620x460")
        panel.resizable(False, False)
        panel.transient(self.root)

        tk.Label(
            panel, text="SECURITY DIAGNOSTICS", bg=BG, fg=TEXT,
            font=("Segoe UI", 15, "bold"), padx=22, pady=18,
        ).pack(anchor="w")
        tk.Label(
            panel,
            text="Faqat operatsion tizim bergan BLE reklama metadata. Ulanish yoki HID ma'lumotlari olinmaydi.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9), padx=22, wraplength=560,
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        status_panel = tk.Frame(panel, bg=PANEL, padx=18, pady=8)
        status_panel.pack(fill="x", padx=22)
        diagnostics = (
            ("Pairing / ulanish", "Ishlatilmaydi — skaner faqat reklama metadata oladi", CYAN),
            ("Shifrlash holati", "NOMA'LUM — ulanish qilinmagani uchun aniqlanmaydi", ORANGE),
            ("Trafikni deshifrlash", "Mavjud emas", MUTED),
            ("Klaviatura tugmalarini yozish", "O'CHIRILGAN — HID/input capture yo'q", GREEN),
        )
        for label, value, color in diagnostics:
            row = tk.Frame(status_panel, bg=PANEL, pady=8)
            row.pack(fill="x")
            tk.Label(
                row, text=label, bg=PANEL, fg=MUTED,
                font=("Segoe UI", 9, "bold"), width=28, anchor="w",
            ).pack(side="left")
            tk.Label(
                row, text=value, bg=PANEL, fg=color,
                font=("Segoe UI", 9, "bold"), wraplength=320, justify="left",
            ).pack(side="left", fill="x", expand=True)

        note = tk.Frame(panel, bg="#1c2a22", padx=16, pady=13)
        note.pack(fill="x", padx=22, pady=16)
        tk.Label(
            note, text="QURILMA EGASI UCHUN XAVFSIZ TEKSHIRUV", bg="#1c2a22",
            fg=GREEN, font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        tk.Label(
            note,
            text="Klaviaturangiz xavfsizligini tekshirish uchun ishlab chiqaruvchi ko'rsatgan pairing va encryption sozlamalarini tekshiring, firmware'ni yangilang va ishlatilmaydigan pairinglarni olib tashlang. Ushbu dastur klaviatura kiritmalarini yig'maydi.",
            bg="#1c2a22", fg=TEXT, font=("Segoe UI", 9), wraplength=540,
            justify="left", pady=7,
        ).pack(anchor="w")
        self._button(panel, "YOPISH", panel.destroy, "#283338", TEXT).pack(
            anchor="e", padx=22, pady=(0, 18),
        )

    def toggle_demo(self) -> None:
        if self.worker and self.worker.is_alive():
            self.stop_scan()
        self.demo_mode = not self.demo_mode
        if self.demo_mode:
            self.mode_text.set("DEMO / SYNTHETIC")
            self.status_text.set("DEMO • sintetik spektr")
            self.chart_title.set("2.4 GHz SPEKTR")
            self.chart_note.set("SINTETIK DEMO • real radio ma'lumoti emas")
            self.demo_button.configure(text="LIVE REJIMGA O'TISH")
        else:
            self.mode_text.set("LIVE / METADATA")
            self.status_text.set("Live BLE skanerlash uchun tugmani bosing")
            self.chart_title.set("BLE RSSI / VAQT")
            self.chart_note.set("OS taqdim etgan RSSI • spektr kanali emas")
            self.demo_button.configure(text="DEMO SPEKTR")
        self.draw_chart()
        self.draw_waterfall()

    def start_scan(self) -> None:
        if BleakScanner is None:
            messagebox.showerror(
                "Kerakli kutubxona topilmadi",
                "Bleak o'rnatilmagan. Terminalda: python -m pip install -r requirements.txt",
            )
            return
        self.demo_mode = False
        self.mode_text.set("LIVE / METADATA")
        self.chart_title.set("BLE RSSI / VAQT")
        self.chart_note.set("OS taqdim etgan RSSI • spektr kanali emas")
        self.demo_button.configure(text="DEMO SPEKTR")
        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status_text.set("BLE reklama metadata kuzatilmoqda…")
        self.worker = threading.Thread(target=self.scan_worker, daemon=True)
        self.worker.start()

    def stop_scan(self) -> None:
        if self.worker and self.worker.is_alive():
            self.stop_event.set()
            self.stop_button.configure(state="disabled")
            self.status_text.set("Skanerlash to'xtatilmoqda…")

    def scan_worker(self) -> None:
        async def run_scan() -> None:
            def detected(device: Any, advertisement: Any) -> None:
                address = getattr(device, "address", "") or ""
                name = (
                    getattr(advertisement, "local_name", None)
                    or getattr(device, "name", None) or "(nomi yo'q)"
                )
                rssi = getattr(advertisement, "rssi", getattr(device, "rssi", None))
                self.events.put(("device", {
                    "address": address, "name": name, "rssi": rssi, "seen": time.time(),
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
            self.events.put(("status", "BLE skanerlash to'xtadi."))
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
                    self.status_text.set(value)
                elif kind == "error":
                    self.status_text.set("Skanerlashda xatolik yuz berdi.")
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
            "name": item["name"] or (old["name"] if old else "(nomi yo'q)"),
            "rssi": item["rssi"],
            "seen": item["seen"],
            "count": old["count"] + 1 if old else 1,
        }
        self.records[address] = record
        if record["rssi"] is not None:
            self.rssi_samples.append((record["seen"], int(record["rssi"])))
            self.rssi_samples = self.rssi_samples[-240:]
            self.rssi_value.configure(text=f"{record['rssi']} dBm")
        self.device_value.configure(text=str(len(self.records)))
        values = (
            record["name"], record["address"],
            f"{record['rssi']} dBm" if record["rssi"] is not None else "—",
            datetime.fromtimestamp(record["seen"]).strftime("%H:%M:%S"),
            record["count"],
        )
        if self.table.exists(address):
            self.table.item(address, values=values)
        else:
            self.table.insert("", "end", iid=address, values=values)
        self.draw_chart()

    def animate(self) -> None:
        if self.demo_mode:
            self.phase += 0.12
            self.draw_chart()
        self.root.after(250, self.animate)

    def animate_waterfall(self) -> None:
        if self.demo_mode:
            self.draw_waterfall()
        self.root.after(900, self.animate_waterfall)

    def draw_chart(self) -> None:
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 280)
        left, right, top, bottom = 54, width - 18, 18, height - 38
        self._draw_grid(canvas, left, right, top, bottom, live=not self.demo_mode)
        if self.demo_mode:
            self._draw_demo_spectrum(canvas, left, right, top, bottom)
        else:
            self._draw_live_rssi(canvas, left, right, top, bottom)

    @staticmethod
    def _draw_grid(
        canvas: tk.Canvas, left: int, right: int, top: int, bottom: int, live: bool,
    ) -> None:
        width = right - left
        height = bottom - top
        for index in range(5):
            y = top + height * index / 4
            canvas.create_line(left, y, right, y, fill=GRID)
            canvas.create_text(
                left - 8, y,
                text=f"{-20 - index * 20:>4}" if live else f"{100 - index * 25:>3}",
                fill=MUTED, anchor="e", font=("Consolas", 8),
            )
        for index in range(9):
            x = left + width * index / 8
            canvas.create_line(x, top, x, bottom, fill=GRID)
            if not live and index % 2 == 0:
                label = f"{2400 + 83.5 * index / 8:.0f} MHz" if index % 2 == 0 else ""
                canvas.create_text(
                    x, bottom + 15, text=label, fill=MUTED,
                    anchor="ne" if index == 8 else "n", font=("Consolas", 8),
                )

    def _draw_demo_spectrum(
        self, canvas: tk.Canvas, left: int, right: int, top: int, bottom: int,
    ) -> None:
        width, height = right - left, bottom - top
        points: list[float] = []
        bins = 240
        peaks = ((2402.0, 7.0, 31), (2426.0, 9.0, 23), (2480.0, 6.0, 29))
        for index in range(bins + 1):
            frequency = 2400 + 83.5 * index / bins
            level = 9 + 1.8 * math.sin(index * 0.28 + self.phase)
            level += 1.0 * math.sin(index * 1.41 + self.phase * 0.7)
            for center, spread, strength in peaks:
                level += strength * math.exp(-((frequency - center) / spread) ** 2)
            level = min(level, 91)
            points.extend((left + width * index / bins, bottom - height * level / 100))
        canvas.create_line(*points, fill=GREEN, width=2, smooth=True)
        for channel, frequency, number in ((37, 2402, 0), (38, 2426, 1), (39, 2480, 2)):
            x = left + width * (frequency - 2400) / 83.5
            canvas.create_line(x, top, x, bottom, fill="#466545", dash=(2, 4))
            canvas.create_text(
                x, top + 8, text=f"BLE {channel}", fill=GREEN,
                anchor="n" if number != 2 else "ne", font=("Consolas", 8, "bold"),
            )
        canvas.create_text(
            left + 6, top + 6, text="AMPLITUDE  (SYNTHETIC)", fill=ORANGE,
            anchor="nw", font=("Consolas", 8, "bold"),
        )
        canvas.create_text(
            right - 4, bottom - 4, text="2400–2483.5 MHz",
            fill=MUTED, anchor="se", font=("Consolas", 8),
        )

    def _draw_live_rssi(
        self, canvas: tk.Canvas, left: int, right: int, top: int, bottom: int,
    ) -> None:
        width, height = right - left, bottom - top
        now = time.time()
        samples = [(stamp, rssi) for stamp, rssi in self.rssi_samples if now - stamp <= 60]
        for index, seconds_ago in enumerate((60, 45, 30, 15, 0)):
            x = left + width * index / 4
            canvas.create_text(
                x, bottom + 15, text=f"-{seconds_ago}s" if seconds_ago else "now",
                fill=MUTED, anchor="n", font=("Consolas", 8),
            )
        if not samples:
            canvas.create_text(
                (left + right) / 2, (top + bottom) / 2,
                text="Skanerlashni boshlang — OS bergan RSSI shu yerda ko'rsatiladi",
                fill=MUTED, font=("Segoe UI", 10),
            )
            return
        points: list[float] = []
        for stamp, rssi in samples:
            x = left + width * max(0, 1 - (now - stamp) / 60)
            y = bottom - height * max(0, min(1, (rssi + 100) / 80))
            points.extend((x, y))
        if len(points) >= 4:
            canvas.create_line(*points, fill=CYAN, width=2, smooth=True)
        else:
            x, y = points
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=CYAN, outline="")
        canvas.create_text(
            left + 6, top + 6, text="RSSI (dBm)", fill=CYAN,
            anchor="nw", font=("Consolas", 8, "bold"),
        )

    def draw_waterfall(self) -> None:
        if not hasattr(self, "waterfall"):
            return
        canvas = self.waterfall
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 60)
        if not self.demo_mode:
            canvas.create_text(
                width / 2, height / 2,
                text="Live spektr/waterfall mavjud emas: adapter OS API kanal o'lchovlarini bermaydi.",
                fill=MUTED, font=("Segoe UI", 9),
            )
            return
        columns, rows = 90, 8
        cell_width, cell_height = width / columns, height / rows
        colors = ("#10231f", "#17372a", "#316337", "#719d3d", "#d0bd47", "#ff8b38")
        for row in range(rows):
            for column in range(columns):
                signal = 0.08 + 0.07 * math.sin(column * 0.21 + self.phase - row * 0.4)
                for center in (2, 28, 86):
                    signal += 0.78 * math.exp(-((column - center) / 3.5) ** 2)
                signal += self.rng.random() * 0.09
                color_index = min(len(colors) - 1, int(signal * len(colors)))
                x1, y1 = column * cell_width, row * cell_height
                canvas.create_rectangle(
                    x1, y1, x1 + cell_width + 1, y1 + cell_height + 1,
                    fill=colors[color_index], outline="",
                )

    def close(self) -> None:
        self.stop_event.set()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    BluetoothMonitorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
