"""
Smart Proximity Alert System — Python Desktop GUI
STM32 NUCLEO-F401RE + VL53L8A1 ToF Sensor
Author: Aaditya Singh | TechBlazers 2.0

v4 changes:
 - New ST logo (theme-aware background)
 - Dark / Light mode toggle (full re-theme, no hardcoded colors)
 - Auto baud rate (460800) — dropdown removed
 - Live sensor config UART command
 - Real-time threshold validation (Danger < Warning < Caution < Safe)
 - Unit selector (mm/cm/m) for thresholds too, bidirectional conversion
 - Buzzer/zone logic always uses latest applied thresholds (GUI-side
   demo + display), and always re-sends full THR command to STM32
   so firmware logic is never stale.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time
import math
import base64
import io
from datetime import datetime
from PIL import Image, ImageTk

# ─────────────────────────────────────────────
#  LOGO — embedded base64 (new ST logo, transparent PNG)
# ─────────────────────────────────────────────
ST_LOGO_B64 = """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"""

# ─────────────────────────────────────────────
#  FIXED CONSTANTS
# ─────────────────────────────────────────────
AUTO_BAUD_RATE = 460800     # matches STM32 USART2 config — no dropdown needed
SENSOR_MAX_MM  = 4000       # VL53L8A1 max range

FS = ("Segoe UI", 9)
FM = ("Segoe UI", 10, "bold")
FL = ("Segoe UI", 11)
FC = ("Consolas", 10)

# ─────────────────────────────────────────────
#  THEMES — every color used anywhere in the GUI
# ─────────────────────────────────────────────
THEMES = {
    "dark": {
        "BG_MAIN":        "#0D1117",
        "BG_CARD":        "#161B22",
        "BG_CARD2":       "#1C2128",
        "BG_INPUT":       "#21262D",
        "ACCENT_BLUE":    "#1F6FEB",
        "TEXT_PRIMARY":   "#E6EDF3",
        "TEXT_SECONDARY": "#8B949E",
        "TEXT_DIM":       "#484F58",
        "BORDER":         "#30363D",
        "C_GREEN":        "#3FB950",
        "C_YELLOW":       "#D29922",
        "C_ORANGE":       "#F0883E",
        "C_RED":          "#F85149",
        "LOGO_BG":        (13, 17, 23, 255),
        "INVALID_BG":     "#3D1418",
        "INVALID_BORDER": "#F85149",
    },
    "light": {
        "BG_MAIN":        "#F6F8FA",
        "BG_CARD":        "#FFFFFF",
        "BG_CARD2":       "#F0F2F5",
        "BG_INPUT":       "#EEF1F4",
        "ACCENT_BLUE":    "#0969DA",
        "TEXT_PRIMARY":   "#1F2328",
        "TEXT_SECONDARY": "#59636E",
        "TEXT_DIM":       "#9098A3",
        "BORDER":         "#D0D7DE",
        "C_GREEN":        "#1A7F37",
        "C_YELLOW":       "#9A6700",
        "C_ORANGE":       "#BC4C00",
        "C_RED":          "#CF222E",
        "LOGO_BG":        (255, 255, 255, 255),
        "INVALID_BG":     "#FFEBE9",
        "INVALID_BORDER": "#CF222E",
    }
}


class ProximityGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Proximity Alert System  |  STM32 NUCLEO-F401RE")
        self.root.geometry("1320x840")
        self.root.minsize(1120, 730)

        # ── Theme state ──
        self.theme_name = "dark"
        self.C = THEMES[self.theme_name]   # active color dict

        # ── Connection / data state ──
        self.serial_port  = None
        self.connected    = False
        self.running      = False
        self.demo_mode    = False

        self.distance_raw = 0
        self.unit_var      = tk.StringVar(value="mm")   # live distance unit
        self.thr_unit_var  = tk.StringVar(value="mm")   # threshold unit

        self.status_str   = tk.StringVar(value="STOPPED")
        self.fps_str      = tk.StringVar(value="0 Hz")
        self.port_var     = tk.StringVar()

        # Thresholds always stored internally in mm (ground truth)
        self.thr_d = tk.IntVar(value=500)
        self.thr_w = tk.IntVar(value=1500)
        self.thr_c = tk.IntVar(value=2500)

        # Display StringVars for threshold entries (unit-converted text)
        self.thr_d_disp = tk.StringVar()
        self.thr_w_disp = tk.StringVar()
        self.thr_c_disp = tk.StringVar()

        # Currently applied (last sent) thresholds — what firmware/demo logic uses
        self.applied_d = 500
        self.applied_w = 1500
        self.applied_c = 2500

        self.buzzer_en    = tk.BooleanVar(value=True)
        self.alert_mode   = tk.StringVar(value="Auto")

        self.sensor_resolution = tk.StringVar(value="8×8")
        self.sensor_timing     = tk.StringVar(value="20ms")
        self.sensor_freq       = tk.StringVar(value="10Hz")

        # Maximum ranging frequency allowed for each timing budget.
        self.MAX_FREQ_FOR_BUDGET = {
            "5ms":   "30Hz",   # 1/0.005 = 200 Hz → sensor HW limit = 30Hz
            "10ms":  "30Hz",   # 1/0.010 = 100 Hz → sensor HW limit = 30Hz
            "20ms":  "30Hz",   # 1/0.020 =  50 Hz → sensor HW limit = 30Hz
            "50ms":  "15Hz",   # 1/0.050 =  20 Hz → 15Hz is highest safe option
            "100ms": "10Hz",   # 1/0.100 =  10 Hz → 10Hz is the exact max
        }
        self.ALL_FREQ_OPTIONS = ["1Hz", "5Hz", "10Hz", "15Hz", "30Hz"]
        self.FREQ_ORDER       = {v: i for i, v in enumerate(self.ALL_FREQ_OPTIONS)}
        self.sensor_applied_label = tk.StringVar(value="Active: 8×8 / 20ms / 10Hz")

        self._last_time = time.time()
        self._fps_count = 0
        self._st_photo  = None
        self._syncing_thr = False   # guard against recursive trace callbacks

        self._style()
        self._build_ui()
        self._refresh_ports()
        self._sync_threshold_display()
        self._validate_thresholds()
        self._tick()

    # ══════════════════════════════════════════
    #  THEME ENGINE
    # ══════════════════════════════════════════
    def _style(self):
        self.ttk_style = ttk.Style()
        self.ttk_style.theme_use("clam")
        self._apply_ttk_style()

    def _apply_ttk_style(self):
        C = self.C
        s = self.ttk_style
        s.configure("TCombobox",
            fieldbackground=C["BG_INPUT"], background=C["BG_INPUT"],
            foreground=C["TEXT_PRIMARY"], bordercolor=C["BORDER"],
            arrowcolor=C["TEXT_SECONDARY"],
            selectbackground=C["ACCENT_BLUE"],
            selectforeground="#FFFFFF")
        s.map("TCombobox",
            fieldbackground=[("readonly", C["BG_INPUT"])],
            foreground=[("readonly", C["TEXT_PRIMARY"])])
        s.configure("TScrollbar",
            background=C["BG_CARD"], troughcolor=C["BG_INPUT"],
            arrowcolor=C["TEXT_SECONDARY"], bordercolor=C["BORDER"])

        # Combobox dropdown listbox colors (via option db)
        self.root.option_add("*TCombobox*Listbox.background", C["BG_INPUT"])
        self.root.option_add("*TCombobox*Listbox.foreground", C["TEXT_PRIMARY"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", C["ACCENT_BLUE"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

    def _toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.C = THEMES[self.theme_name]
        self._apply_ttk_style()
        self._rebuild_ui()
        self._log(f"Switched to {self.theme_name.title()} Mode")

    def _rebuild_ui(self):
        """Tear down and rebuild every widget with the new theme colors."""
        for child in self.root.winfo_children():
            child.destroy()
        self.root.configure(bg=self.C["BG_MAIN"])
        self._build_ui()
        self._refresh_ports()
        self._sync_threshold_display()
        self._validate_thresholds()
        self._update_dist_display()
        self._refresh_zone_ranges()
        self._draw_zone_bar()
        self._set_conn(self.connected)

    # ══════════════════════════════════════════
    #  BUILD UI
    # ══════════════════════════════════════════
    def _build_ui(self):
        C = self.C
        self.root.configure(bg=C["BG_MAIN"])
        self._build_header()
        content = tk.Frame(self.root, bg=C["BG_MAIN"])
        content.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        content.columnconfigure(0, weight=22)
        content.columnconfigure(1, weight=35)
        content.columnconfigure(2, weight=22)
        content.rowconfigure(0, weight=1)
        self._build_left(content)
        self._build_center(content)
        self._build_right(content)
        self._build_statusbar()

    # ── HEADER ────────────────────────────────
    def _build_header(self):
        C = self.C
        hdr = tk.Frame(self.root, bg=C["BG_CARD"], height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        try:
            raw = base64.b64decode(ST_LOGO_B64)
            img = Image.open(io.BytesIO(raw)).convert("RGBA")
            target_h = 44
            ratio = img.width / img.height
            img = img.resize((int(target_h * ratio), target_h), Image.LANCZOS)

            # Dark mode: invert logo to white so it shows on dark background
            r, g, b, a = img.split()
            if self.theme_name == "dark":
                white = Image.new("L", img.size, 255)
                img = Image.merge("RGBA", (white, white, white, a))

            bg = Image.new("RGBA", img.size, C["LOGO_BG"])
            bg.paste(img, mask=img.split()[3])
            self._st_photo = ImageTk.PhotoImage(bg)
            tk.Label(hdr, image=self._st_photo, bg=C["BG_CARD"]).place(x=14, y=10)
            title_x = 14 + img.width + 16
        except Exception:
            tk.Label(hdr, text="ST", bg=C["ACCENT_BLUE"], fg="white",
                     font=("Segoe UI", 14, "bold"),
                     padx=10, pady=6).place(x=12, y=14)
            title_x = 76

        tk.Label(hdr, text="Smart Proximity Alert System",
                 bg=C["BG_CARD"], fg=C["TEXT_PRIMARY"],
                 font=("Segoe UI", 14, "bold")).place(x=title_x, y=10)
        tk.Label(hdr, text="STM32 NUCLEO-F401RE  ·  VL53L8A1 ToF Sensor  ·  Max Range: 4 m",
                 bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS).place(x=title_x, y=36)

        self.clock_lbl = tk.Label(hdr, text="", bg=C["BG_CARD"],
                                   fg=C["TEXT_SECONDARY"], font=FS)
        self.clock_lbl.place(relx=0.62, y=16)

        # Theme toggle button
        toggle_text = "🌙  Dark" if self.theme_name == "dark" else "☀️  Light"
        tk.Button(hdr, text=toggle_text, bg=C["BG_INPUT"],
                  fg=C["TEXT_PRIMARY"], relief="flat", bd=0,
                  padx=10, pady=4, font=FS, cursor="hand2",
                  command=self._toggle_theme).place(relx=0.74, y=14)

        tk.Button(hdr, text="● Demo Mode", bg=C["BG_INPUT"],
                  fg=C["TEXT_SECONDARY"], relief="flat", bd=0,
                  padx=10, pady=4, font=FS, cursor="hand2",
                  command=self._toggle_demo).place(relx=0.74, y=40)

        self.conn_badge = tk.Label(hdr, text="⬤  DISCONNECTED",
                                    bg=C["BG_CARD"], fg=C["C_RED"],
                                    font=("Segoe UI", 10, "bold"))
        self.conn_badge.place(relx=0.88, y=16)

        tk.Frame(hdr, bg=C["BORDER"], height=1).pack(side="bottom", fill="x")

    # ── LEFT ──────────────────────────────────
    def _build_left(self, parent):
        C = self.C
        left = tk.Frame(parent, bg=C["BG_MAIN"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=8)

        self._card(left, "🔌  Connection", self._build_conn).pack(fill="x", pady=(0, 8))
        self._card(left, "⚙️  Zone Thresholds", self._build_thresholds).pack(fill="x", pady=(0, 8))
        self._card(left, "🔔  Buzzer Control", self._build_buzzer).pack(fill="x", pady=(0, 8))

    def _build_conn(self, p):
        C = self.C
        r1 = tk.Frame(p, bg=C["BG_CARD"])
        r1.pack(fill="x", pady=3)
        tk.Label(r1, text="Port", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS, width=7, anchor="w").pack(side="left")
        self.port_cb = ttk.Combobox(r1, textvariable=self.port_var, width=14, font=FS)
        self.port_cb.pack(side="left", padx=4)
        tk.Button(r1, text="↻", bg=C["BG_INPUT"], fg=C["TEXT_PRIMARY"],
                  relief="flat", bd=0, padx=6, font=FL, cursor="hand2",
                  command=self._refresh_ports).pack(side="left")

        # Auto baud rate notice — no dropdown
        r2 = tk.Frame(p, bg=C["BG_CARD"])
        r2.pack(fill="x", pady=3)
        tk.Label(r2, text="Baud", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS, width=7, anchor="w").pack(side="left")
        tk.Label(r2, text=f"{AUTO_BAUD_RATE}  (auto)",
                 bg=C["BG_INPUT"], fg=C["TEXT_PRIMARY"],
                 font=FC, padx=8, pady=2).pack(side="left", padx=4)

        br = tk.Frame(p, bg=C["BG_CARD"])
        br.pack(fill="x", pady=(8, 2))
        self.conn_btn = tk.Button(br, text="Connect", bg=C["ACCENT_BLUE"], fg="white",
                                   relief="flat", bd=0, padx=12, pady=5,
                                   font=FM, cursor="hand2", command=self._connect)
        self.conn_btn.pack(side="left", padx=(0, 6))
        tk.Button(br, text="Disconnect", bg=C["BG_INPUT"], fg=C["TEXT_SECONDARY"],
                  relief="flat", bd=0, padx=12, pady=5, font=FS,
                  cursor="hand2", command=self._disconnect).pack(side="left")

    # ── THRESHOLDS (with validation + units) ──
    def _build_thresholds(self, p):
        C = self.C

        info_row = tk.Frame(p, bg=C["BG_CARD"])
        info_row.pack(fill="x", pady=(0, 6))
        tk.Label(info_row,
                 text="Sensor max range: 4000 mm  |  Rule: Danger < Warning < Caution < Safe",
                 bg=C["BG_CARD"], fg=C["TEXT_DIM"],
                 font=("Segoe UI", 8)).pack(side="left")

        # Unit selector for thresholds
        unit_row = tk.Frame(p, bg=C["BG_CARD"])
        unit_row.pack(fill="x", pady=(0, 8))
        tk.Label(unit_row, text="Threshold Unit:", bg=C["BG_CARD"],
                 fg=C["TEXT_SECONDARY"], font=FS).pack(side="left")
        for u in ["mm", "cm", "m"]:
            tk.Radiobutton(unit_row, text=u, variable=self.thr_unit_var, value=u,
                           bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                           selectcolor=C["BG_INPUT"], activebackground=C["BG_CARD"],
                           font=FS, command=self._sync_threshold_display
                           ).pack(side="left", padx=3)

        bar_frame = tk.Frame(p, bg=C["BG_CARD"])
        bar_frame.pack(fill="x", pady=(0, 10))
        self.zone_bar = tk.Canvas(bar_frame, height=22, bg=C["BG_CARD"], highlightthickness=0)
        self.zone_bar.pack(fill="x")
        self.root.after(50, self._draw_zone_bar)

        self.thr_entries = {}   # name -> (entry_widget, frame_widget)

        self._thr_block(p, "🔴  DANGER", C["C_RED"], self.thr_d, self.thr_d_disp,
                         "danger", "Buzzer: Continuous ON")
        self._thr_block(p, "🟠  WARNING", C["C_ORANGE"], self.thr_w, self.thr_w_disp,
                         "warning", "Buzzer: Fast Beep")
        self._thr_block(p, "🟡  CAUTION", C["C_YELLOW"], self.thr_c, self.thr_c_disp,
                         "caution", "Buzzer: Slow Beep")

        safe_f = tk.Frame(p, bg=C["BG_INPUT"], pady=6, padx=8)
        safe_f.pack(fill="x", pady=(2, 6))
        tk.Label(safe_f, text="🟢  SAFE", bg=C["BG_INPUT"], fg=C["C_GREEN"],
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.safe_range_lbl = tk.Label(safe_f, text="", bg=C["BG_INPUT"],
                                        fg=C["TEXT_SECONDARY"], font=("Segoe UI", 8))
        self.safe_range_lbl.pack(anchor="w")

        # Validation feedback label
        self.thr_error_lbl = tk.Label(p, text="", bg=C["BG_CARD"],
                                       fg=C["C_RED"], font=("Segoe UI", 8, "bold"),
                                       wraplength=220, justify="left")
        self.thr_error_lbl.pack(anchor="w", pady=(4, 0))

        self.apply_thr_btn = tk.Button(p, text="✔  Apply Thresholds",
                  bg=C["ACCENT_BLUE"], fg="white",
                  relief="flat", bd=0, padx=14, pady=6,
                  font=FM, cursor="hand2", command=self._send_thresholds)
        self.apply_thr_btn.pack(pady=(8, 2))

        tk.Button(p, text="Reset to Default", bg=C["BG_INPUT"], fg=C["TEXT_SECONDARY"],
                  relief="flat", bd=0, padx=10, pady=4, font=FS,
                  cursor="hand2", command=self._reset_thresholds).pack(pady=(2, 0))

    def _thr_block(self, parent, label, color, var_mm, disp_var, key, tooltip):
        C = self.C
        f = tk.Frame(parent, bg=C["BG_INPUT"], pady=6, padx=8)
        f.pack(fill="x", pady=3)

        top = tk.Frame(f, bg=C["BG_INPUT"])
        top.pack(fill="x")
        tk.Label(top, text=label, bg=C["BG_INPUT"], fg=color,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(top, text=tooltip, bg=C["BG_INPUT"], fg=C["TEXT_DIM"],
                 font=("Segoe UI", 7), justify="right").pack(side="right")

        mid = tk.Frame(f, bg=C["BG_INPUT"])
        mid.pack(fill="x", pady=(4, 0))

        sl = tk.Scale(mid, from_=0, to=SENSOR_MAX_MM,
                      orient="horizontal", variable=var_mm,
                      bg=C["BG_INPUT"], fg=C["TEXT_PRIMARY"],
                      troughcolor=C["BG_MAIN"], highlightthickness=0,
                      activebackground=color, sliderrelief="flat",
                      length=120, showvalue=False, resolution=10,
                      command=lambda v: self._on_slider_change(key))
        sl.pack(side="left", padx=4)

        ent = tk.Entry(mid, textvariable=disp_var, width=7,
                       bg=C["BG_MAIN"], fg=C["TEXT_PRIMARY"],
                       insertbackground=C["TEXT_PRIMARY"], relief="flat", bd=1,
                       font=FC, highlightbackground=C["BORDER"],
                       highlightthickness=1)
        ent.pack(side="left", padx=4)
        ent.bind("<KeyRelease>", lambda e: self._on_entry_change(key))

        tk.Label(mid, textvariable=self.thr_unit_var, bg=C["BG_INPUT"],
                 fg=C["TEXT_DIM"], font=FS).pack(side="left")

        self.thr_entries[key] = (ent, f)

    # ── unit <-> mm conversion ──
    def _mm_to_unit(self, mm, unit):
        if unit == "cm":
            return round(mm / 10, 1)
        if unit == "m":
            return round(mm / 1000, 3)
        return int(mm)

    def _unit_to_mm(self, val, unit):
        if unit == "cm":
            return val * 10
        if unit == "m":
            return val * 1000
        return val

    def _sync_threshold_display(self):
        """Push internal mm IntVars -> display StringVars in current unit."""
        u = self.thr_unit_var.get()
        self._syncing_thr = True
        self.thr_d_disp.set(str(self._mm_to_unit(self.thr_d.get(), u)))
        self.thr_w_disp.set(str(self._mm_to_unit(self.thr_w.get(), u)))
        self.thr_c_disp.set(str(self._mm_to_unit(self.thr_c.get(), u)))
        self._syncing_thr = False
        self._draw_zone_bar()
        self._refresh_zone_ranges()

    def _on_slider_change(self, key):
        """Scale widget changed -> var_mm already updated by tk -> refresh display text."""
        if self._syncing_thr:
            return
        u = self.thr_unit_var.get()
        if key == "danger":
            self.thr_d_disp.set(str(self._mm_to_unit(self.thr_d.get(), u)))
        elif key == "warning":
            self.thr_w_disp.set(str(self._mm_to_unit(self.thr_w.get(), u)))
        elif key == "caution":
            self.thr_c_disp.set(str(self._mm_to_unit(self.thr_c.get(), u)))
        self._validate_thresholds()
        self._draw_zone_bar()
        self._refresh_zone_ranges()

    def _on_entry_change(self, key):
        """User typed in an entry -> convert to mm -> update IntVar."""
        if self._syncing_thr:
            return
        u = self.thr_unit_var.get()
        disp_map = {"danger": self.thr_d_disp, "warning": self.thr_w_disp, "caution": self.thr_c_disp}
        var_map  = {"danger": self.thr_d, "warning": self.thr_w, "caution": self.thr_c}
        try:
            raw = float(disp_map[key].get())
            mm  = int(round(self._unit_to_mm(raw, u)))
            mm  = max(0, min(mm, SENSOR_MAX_MM))
            self._syncing_thr = True
            var_map[key].set(mm)
            self._syncing_thr = False
        except (ValueError, TypeError):
            pass  # invalid partial input while typing — handled by validation below
        self._validate_thresholds()
        self._draw_zone_bar()
        self._refresh_zone_ranges()

    # ── REAL-TIME VALIDATION ──
    def _validate_thresholds(self):
        C = self.C
        d, w, c = self.thr_d.get(), self.thr_w.get(), self.thr_c.get()
        errors = []

        if not (d < w):
            errors.append("Danger must be < Warning")
        if not (w < c):
            errors.append("Warning must be < Caution")
        if not (c <= SENSOR_MAX_MM):
            errors.append(f"Caution must be ≤ {SENSOR_MAX_MM} mm (sensor max)")
        if d < 0:
            errors.append("Danger cannot be negative")

        valid = len(errors) == 0

        # Highlight invalid fields
        bad_keys = set()
        if not (d < w):
            bad_keys.add("danger"); bad_keys.add("warning")
        if not (w < c):
            bad_keys.add("warning"); bad_keys.add("caution")
        if not (c <= SENSOR_MAX_MM):
            bad_keys.add("caution")

        for key, (ent, frame) in self.thr_entries.items():
            if key in bad_keys:
                ent.config(highlightbackground=C["INVALID_BORDER"],
                          highlightcolor=C["INVALID_BORDER"], bg=C["INVALID_BG"])
            else:
                ent.config(highlightbackground=C["BORDER"],
                          highlightcolor=C["BORDER"], bg=C["BG_MAIN"])

        if valid:
            self.thr_error_lbl.config(text="")
            self.apply_thr_btn.config(state="normal", bg=C["ACCENT_BLUE"], cursor="hand2")
        else:
            self.thr_error_lbl.config(text="⚠ " + "  |  ".join(errors))
            self.apply_thr_btn.config(state="disabled", bg=C["TEXT_DIM"], cursor="arrow")

        return valid

    def _draw_zone_bar(self):
        if not hasattr(self, "zone_bar"):
            return
        C = self.C
        self.zone_bar.delete("all")
        self.zone_bar.update_idletasks()
        W = self.zone_bar.winfo_width() or 200
        H = 22
        d = max(0, min(self.thr_d.get(), SENSOR_MAX_MM))
        w = max(d, min(self.thr_w.get(), SENSOR_MAX_MM))
        c = max(w, min(self.thr_c.get(), SENSOR_MAX_MM))
        zones = [
            (0, d, C["C_RED"], "DANGER"),
            (d, w, C["C_ORANGE"], "WARN"),
            (w, c, C["C_YELLOW"], "CAUT"),
            (c, SENSOR_MAX_MM, C["C_GREEN"], "SAFE"),
        ]
        for s, e, col, lbl in zones:
            x1 = int(s / SENSOR_MAX_MM * W)
            x2 = int(e / SENSOR_MAX_MM * W)
            if x2 > x1:
                self.zone_bar.create_rectangle(x1, 2, x2, H - 2, fill=col, outline="")
                if x2 - x1 > 24:
                    self.zone_bar.create_text((x1 + x2) // 2, H // 2, text=lbl,
                                               fill="white", font=("Segoe UI", 7, "bold"))

    def _build_buzzer(self, p):
        C = self.C
        r = tk.Frame(p, bg=C["BG_CARD"])
        r.pack(fill="x", pady=4)
        tk.Checkbutton(r, text="Enable Buzzer", variable=self.buzzer_en,
                       bg=C["BG_CARD"], fg=C["TEXT_PRIMARY"],
                       selectcolor=C["BG_INPUT"], activebackground=C["BG_CARD"],
                       font=FL).pack(side="left")

        tk.Label(p, text="Alert Mode", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS).pack(anchor="w", pady=(6, 2))
        ttk.Combobox(p, textvariable=self.alert_mode,
                     values=["Auto", "Continuous", "Fast Beep", "Slow Beep", "Mute"],
                     width=18, font=FS, state="readonly").pack(anchor="w")

        br = tk.Frame(p, bg=C["BG_CARD"])
        br.pack(fill="x", pady=(8, 2))
        tk.Button(br, text="Test Buzzer", bg=C["BG_INPUT"], fg=C["TEXT_PRIMARY"],
                  relief="flat", bd=0, padx=10, pady=5, font=FS,
                  cursor="hand2", command=self._test_buzzer).pack(side="left", padx=(0, 6))
        tk.Button(br, text="Apply", bg=C["ACCENT_BLUE"], fg="white",
                  relief="flat", bd=0, padx=10, pady=5, font=FS,
                  cursor="hand2", command=self._send_buzzer_config).pack(side="left")

    # ── CENTER ────────────────────────────────
    def _build_center(self, parent):
        C = self.C
        center = tk.Frame(parent, bg=C["BG_MAIN"])
        center.grid(row=0, column=1, sticky="nsew", padx=4, pady=8)

        dc = tk.Frame(center, bg=C["BG_CARD"], highlightbackground=C["BORDER"], highlightthickness=1)
        dc.pack(fill="x", pady=(0, 8))

        tk.Label(dc, text="LIVE DISTANCE", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=("Segoe UI", 9, "bold")).pack(pady=(14, 0))

        self.dist_lbl = tk.Label(dc, text="----", bg=C["BG_CARD"], fg=C["TEXT_PRIMARY"],
                                  font=("Segoe UI", 54, "bold"))
        self.dist_lbl.pack()

        unit_row = tk.Frame(dc, bg=C["BG_CARD"])
        unit_row.pack(pady=(0, 4))
        self.unit_lbl = tk.Label(unit_row, text="mm", bg=C["BG_CARD"],
                                  fg=C["TEXT_SECONDARY"], font=("Segoe UI", 14))
        self.unit_lbl.pack(side="left", padx=(0, 10))
        for u in ["mm", "cm", "m"]:
            tk.Radiobutton(unit_row, text=u, variable=self.unit_var, value=u,
                           bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                           selectcolor=C["BG_INPUT"], activebackground=C["BG_CARD"],
                           font=FS, command=self._update_dist_display).pack(side="left", padx=2)

        tk.Label(dc, text="Sensor Max Range: 4000 mm  (4 m)", bg=C["BG_CARD"],
                 fg=C["TEXT_DIM"], font=("Segoe UI", 8)).pack(pady=(0, 4))

        self.zone_lbl = tk.Label(dc, text="ZONE: ---", bg=C["BG_CARD"],
                                  fg=C["TEXT_SECONDARY"], font=("Segoe UI", 12, "bold"))
        self.zone_lbl.pack(pady=(0, 14))

        ic = tk.Frame(center, bg=C["BG_CARD"], highlightbackground=C["BORDER"], highlightthickness=1)
        ic.pack(fill="x", pady=(0, 8))
        tk.Label(ic, text="ALERT STATUS", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=("Segoe UI", 9, "bold")).pack(pady=(10, 4))

        self.alert_canvas = tk.Canvas(ic, width=70, height=70, bg=C["BG_CARD"], highlightthickness=0)
        self.alert_canvas.pack()
        self.alert_circle = self.alert_canvas.create_oval(5, 5, 65, 65, fill=C["TEXT_DIM"], outline="")

        self.alert_lbl = tk.Label(ic, text="---", bg=C["BG_CARD"], fg=C["TEXT_DIM"],
                                   font=("Segoe UI", 14, "bold"))
        self.alert_lbl.pack(pady=(4, 12))

        zrow = tk.Frame(center, bg=C["BG_MAIN"])
        zrow.pack(fill="x", pady=(0, 8))
        for i in range(4):
            zrow.columnconfigure(i, weight=1)

        self.zone_cards = {}
        zones = [("SAFE", "C_GREEN"), ("CAUTION", "C_YELLOW"), ("WARNING", "C_ORANGE"), ("DANGER", "C_RED")]
        for i, (name, ckey) in enumerate(zones):
            f = tk.Frame(zrow, bg=C["BG_CARD2"], highlightbackground=C["BORDER"], highlightthickness=1)
            f.grid(row=0, column=i, sticky="nsew", padx=3, pady=2)
            dot = tk.Label(f, text="⬤", bg=C["BG_CARD2"], fg=C["TEXT_DIM"], font=("Segoe UI", 14))
            dot.pack(pady=(8, 2))
            nl = tk.Label(f, text=name, bg=C["BG_CARD2"], fg=C["TEXT_DIM"], font=("Segoe UI", 8, "bold"))
            nl.pack()
            rl = tk.Label(f, text="---", bg=C["BG_CARD2"], fg=C["TEXT_DIM"], font=("Segoe UI", 7))
            rl.pack(pady=(2, 8))
            self.zone_cards[name] = (f, dot, nl, rl, ckey)

        self._refresh_zone_ranges()

        mr = tk.Frame(center, bg=C["BG_MAIN"])
        mr.pack(fill="x")
        mr.columnconfigure(0, weight=1)
        mr.columnconfigure(1, weight=1)
        self._mini(mr, "Sensor Status", self.status_str, 0)
        self._mini(mr, "Update Rate", self.fps_str, 1)

    def _mini(self, parent, title, var, col):
        C = self.C
        f = tk.Frame(parent, bg=C["BG_CARD"], highlightbackground=C["BORDER"], highlightthickness=1)
        f.grid(row=0, column=col, sticky="nsew", padx=3, pady=2)
        tk.Label(f, text=title, bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"], font=FS).pack(pady=(6, 2))
        tk.Label(f, textvariable=var, bg=C["BG_CARD"], fg=C["TEXT_PRIMARY"],
                 font=("Segoe UI", 11, "bold")).pack(pady=(0, 6))

    # ── RIGHT ─────────────────────────────────
    def _build_right(self, parent):
        C = self.C
        right = tk.Frame(parent, bg=C["BG_MAIN"])
        right.grid(row=0, column=2, sticky="nsew", padx=(8, 0), pady=8)
        self._card(right, "🎯  Sensor Configuration", self._build_sensor).pack(fill="x", pady=(0, 8))
        self._card(right, "📡  UART Log", self._build_log).pack(fill="both", expand=True, pady=(0, 8))

    def _build_sensor(self, p):
        C = self.C

        # ── Resolution ──────────────────────────────────────────────────────
        row_res = tk.Frame(p, bg=C["BG_CARD"])
        row_res.pack(fill="x", pady=4)
        tk.Label(row_res, text="Resolution", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS, width=13, anchor="w").pack(side="left")
        ttk.Combobox(row_res, textvariable=self.sensor_resolution,
                     values=["4×4", "8×8"], width=10,
                     font=FS, state="readonly").pack(side="left")

        # ── Timing Budget ────────────────────────────────────────────────────
        row_tb = tk.Frame(p, bg=C["BG_CARD"])
        row_tb.pack(fill="x", pady=4)
        tk.Label(row_tb, text="Timing Budget", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS, width=13, anchor="w").pack(side="left")
        ttk.Combobox(row_tb, textvariable=self.sensor_timing,
                     values=["5ms", "10ms", "20ms", "50ms", "100ms"], width=10,
                     font=FS, state="readonly").pack(side="left")

        # ── Ranging Frequency ────────────────────────────────────────────────
        row_rf = tk.Frame(p, bg=C["BG_CARD"])
        row_rf.pack(fill="x", pady=4)
        tk.Label(row_rf, text="Rang. Freq", bg=C["BG_CARD"], fg=C["TEXT_SECONDARY"],
                 font=FS, width=13, anchor="w").pack(side="left")
        self._freq_cb = ttk.Combobox(row_rf, textvariable=self.sensor_freq,
                                     values=self.ALL_FREQ_OPTIONS, width=10,
                                     font=FS, state="readonly")
        self._freq_cb.pack(side="left")

        # ── Warning label (hidden until conflict) ────────────────────────────
        self._sensor_warn_lbl = tk.Label(p, text="", bg=C["BG_CARD"],
                                          fg=C["C_RED"],
                                          font=("Segoe UI", 8, "bold"),
                                          wraplength=200, justify="left")
        self._sensor_warn_lbl.pack(anchor="w", pady=(4, 0))

        # ── Active config label ──────────────────────────────────────────────
        tk.Label(p, textvariable=self.sensor_applied_label, bg=C["BG_CARD"],
                 fg=C["C_GREEN"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(2, 2))

        # ── Buttons ──────────────────────────────────────────────────────────
        br = tk.Frame(p, bg=C["BG_CARD"])
        br.pack(fill="x", pady=(6, 2))
        tk.Button(br, text="Start", bg=C["C_GREEN"], fg="white", relief="flat",
                  bd=0, padx=10, pady=5, font=FS, cursor="hand2",
                  command=self._start_ranging).pack(side="left", padx=(0, 4))
        tk.Button(br, text="Stop", bg=C["C_RED"], fg="white", relief="flat",
                  bd=0, padx=10, pady=5, font=FS, cursor="hand2",
                  command=self._stop_ranging).pack(side="left", padx=(0, 4))
        self._sensor_apply_btn = tk.Button(
            br, text="Apply", bg=C["ACCENT_BLUE"], fg="white", relief="flat",
            bd=0, padx=10, pady=5, font=FS, cursor="hand2",
            command=self._send_sensor)
        self._sensor_apply_btn.pack(side="left")

        # ── Bind change callbacks ────────────────────────────────────────────
        self.sensor_timing.trace_add("write", lambda *_: self._on_sensor_change())
        self.sensor_freq.trace_add("write",   lambda *_: self._on_sensor_change())
        self._on_sensor_change()   # set correct initial state

    def _on_sensor_change(self):
        """Validate Timing Budget vs Ranging Frequency compatibility.
        - Rebuilds freq dropdown to only show valid options for selected budget.
        - Shows red warning and hides Apply if selection is incompatible.
        """
        C = self.C
        tb  = self.sensor_timing.get()
        rf  = self.sensor_freq.get()

        max_freq = self.MAX_FREQ_FOR_BUDGET.get(tb, "30Hz")
        max_idx  = self.FREQ_ORDER.get(max_freq, len(self.ALL_FREQ_OPTIONS) - 1)

        # Rebuild dropdown — only compatible options visible
        valid_opts = [f for f in self.ALL_FREQ_OPTIONS
                      if self.FREQ_ORDER[f] <= max_idx]
        self._freq_cb.config(values=valid_opts)

        cur_idx = self.FREQ_ORDER.get(rf, 0)
        if cur_idx > max_idx:
            budget_ms = int(tb.replace("ms", ""))
            theory_hz = round(1000 / budget_ms, 1)
            self._sensor_warn_lbl.config(
                text=(f"⚠  {rf} is too fast for {tb} budget!\n"
                      f"Max = {theory_hz} Hz  →  use ≤ {max_freq}")
            )
            self._sensor_apply_btn.pack_forget()
        else:
            self._sensor_warn_lbl.config(text="")
            if not self._sensor_apply_btn.winfo_ismapped():
                self._sensor_apply_btn.pack(side="left")

    def _build_log(self, p):
        C = self.C
        self.log_text = tk.Text(p, bg=C["BG_INPUT"], fg=C["C_GREEN"], font=FC,
                                 relief="flat", bd=0, wrap="word",
                                 state="disabled", height=10,
                                 insertbackground=C["TEXT_PRIMARY"])
        self.log_text.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(p, command=self.log_text.yview)
        sb.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=sb.set)

        br = tk.Frame(p, bg=C["BG_CARD"])
        br.pack(fill="x", pady=(4, 0))
        tk.Button(br, text="Clear Log", bg=C["BG_INPUT"], fg=C["TEXT_SECONDARY"],
                  relief="flat", bd=0, padx=8, pady=4, font=FS,
                  cursor="hand2", command=self._clear_log).pack(side="left")
        tk.Label(br, text="Future: CSV · Graph · Export", bg=C["BG_CARD"],
                 fg=C["TEXT_DIM"], font=("Segoe UI", 8)).pack(side="right")

    # ── STATUS BAR ────────────────────────────
    def _build_statusbar(self):
        C = self.C
        bar = tk.Frame(self.root, bg=C["BG_CARD2"], height=26)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)
        tk.Frame(bar, bg=C["BORDER"], height=1).pack(side="top", fill="x")
        self.sb_uart = tk.Label(bar, text="⬤ UART Disconnected", bg=C["BG_CARD2"],
                                 fg=C["C_RED"], font=FS)
        self.sb_uart.pack(side="left", padx=12)
        self.sb_sensor = tk.Label(bar, text="⬤ Sensor: ---", bg=C["BG_CARD2"],
                                   fg=C["TEXT_DIM"], font=FS)
        self.sb_sensor.pack(side="left", padx=12)
        tk.Label(bar, text="VL53L8A1  |  Max 4 m  |  TechBlazers 2.0  |  Aaditya Singh",
                 bg=C["BG_CARD2"], fg=C["TEXT_DIM"], font=FS).pack(side="right", padx=12)

    # ══════════════════════════════════════════
    #  CARD HELPER
    # ══════════════════════════════════════════
    def _card(self, parent, title, builder):
        C = self.C
        outer = tk.Frame(parent, bg=C["BG_CARD"], highlightbackground=C["BORDER"], highlightthickness=1)
        tk.Label(outer, text=title, bg=C["BG_CARD"], fg=C["TEXT_PRIMARY"], font=FM
                 ).pack(anchor="w", padx=12, pady=(8, 4))
        tk.Frame(outer, bg=C["BORDER"], height=1).pack(fill="x")
        inner = tk.Frame(outer, bg=C["BG_CARD"])
        inner.pack(fill="both", expand=True, padx=12, pady=8)
        builder(inner)
        return outer

    # ══════════════════════════════════════════
    #  ZONE RANGE LABELS  (uses APPLIED thresholds, not just slider position)
    # ══════════════════════════════════════════
    def _refresh_zone_ranges(self):
        d, w, c = self.thr_d.get(), self.thr_w.get(), self.thr_c.get()
        ranges = {
            "DANGER":  f"0 – {d} mm",
            "WARNING": f"{d} – {w} mm",
            "CAUTION": f"{w} – {c} mm",
            "SAFE":    f"{c} – 4000 mm",
        }
        for name, (f, dot, nl, rl, ckey) in self.zone_cards.items():
            rl.config(text=ranges[name])
        if hasattr(self, "safe_range_lbl"):
            self.safe_range_lbl.config(text=f"↑  →  4000 mm  (Buzzer: OFF)  |  starts at {c} mm")

    # ══════════════════════════════════════════
    #  DISTANCE DISPLAY
    # ══════════════════════════════════════════
    def _update_dist_display(self):
        self._show_distance(self.distance_raw)

    def _show_distance(self, mm):
        self.distance_raw = mm
        unit = self.unit_var.get()
        if unit == "cm":
            txt, utxt = f"{mm/10:.1f}", "cm"
        elif unit == "m":
            txt, utxt = f"{mm/1000:.3f}", "m"
        else:
            txt, utxt = str(mm), "mm"
        self.dist_lbl.config(text=txt)
        self.unit_lbl.config(text=utxt)

    # ══════════════════════════════════════════
    #  SERIAL
    # ══════════════════════════════════════════
    def _refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_cb["values"] = ports
        if ports:
            self.port_var.set(ports[0])

    def _connect(self):
        try:
            self.serial_port = serial.Serial(self.port_var.get(), AUTO_BAUD_RATE, timeout=1)
            self.connected = True
            self.running = True
            self._set_conn(True)
            self._log(f"Connected {self.port_var.get()} @ {AUTO_BAUD_RATE} (auto)")
            threading.Thread(target=self._read_loop, daemon=True).start()
            # Push current thresholds + sensor config immediately on connect
            self._send_thresholds(force=True)
            self._send_sensor()
        except Exception as e:
            self._log(f"ERROR: {e}")
            messagebox.showerror("Connection Failed", str(e))

    def _disconnect(self):
        self.running = False
        self.connected = False
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self._set_conn(False)
        self._log("Disconnected")

    def _set_conn(self, c):
        C = self.C
        if c:
            self.conn_badge.config(text="⬤  CONNECTED", fg=C["C_GREEN"])
            self.sb_uart.config(text="⬤ UART Connected", fg=C["C_GREEN"])
            self.conn_btn.config(text="Reconnect")
        else:
            self.conn_badge.config(text="⬤  DISCONNECTED", fg=C["C_RED"])
            self.sb_uart.config(text="⬤ UART Disconnected", fg=C["C_RED"])
            self.conn_btn.config(text="Connect")

    def _read_loop(self):
        while self.running and self.serial_port and self.serial_port.is_open:
            try:
                line = self.serial_port.readline().decode("utf-8", errors="ignore").strip()
                if line:
                    self.root.after(0, self._parse, line)
            except Exception as e:
                self.root.after(0, self._log, f"RX Err: {e}")
                break

    def _parse(self, line):
        self._log(line)
        try:
            parts = dict(p.split(":") for p in line.split(",") if ":" in p)
            if "DIST" in parts:
                d = int(parts["DIST"])
                # Always recompute zone on the GUI side using the *applied* thresholds,
                # so the displayed zone/alert is never out of sync with what was last sent.
                zone = self._get_zone(d)
                alert = self._zone_alert(zone)
                self._update_all(d, zone, alert, parts.get("STATUS", "RUNNING"))
            self._fps_count += 1
        except Exception:
            pass

    def _send(self, msg):
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write((msg + "\n").encode())
                self._log(f"TX: {msg}")
            except Exception as e:
                self._log(f"TX Err: {e}")
        else:
            self._log(f"[Demo] CMD: {msg}")

    # ── THRESHOLDS — always re-sent in full, never partial/stale ──
    def _send_thresholds(self, force=False):
        if not self._validate_thresholds() and not force:
            self._log("Thresholds invalid — not sent")
            return
        d, w, c = self.thr_d.get(), self.thr_w.get(), self.thr_c.get()
        self.applied_d, self.applied_w, self.applied_c = d, w, c
        self._send(f"THR:{d},{w},{c}")
        self._refresh_zone_ranges()
        self._draw_zone_bar()
        self._log(f"Thresholds applied → D={d} W={w} C={c} mm")

    def _reset_thresholds(self):
        self.thr_d.set(500)
        self.thr_w.set(1500)
        self.thr_c.set(2500)
        self._sync_threshold_display()
        self._validate_thresholds()

    def _send_buzzer_config(self):
        en = 1 if self.buzzer_en.get() else 0
        self._send(f"BUZZ:{en},{self.alert_mode.get()}")

    # ── SENSOR CONFIG — live, sent to STM32, label updated ──
    def _send_sensor(self):
        res = self.sensor_resolution.get()
        tb  = self.sensor_timing.get()
        rf  = self.sensor_freq.get()
        self._send(f"SENSOR:{res},{tb},{rf}")
        self.sensor_applied_label.set(f"Active: {res} / {tb} / {rf}")
        self._log(f"Sensor config applied → {res}, {tb}, {rf}")

    def _start_ranging(self):
        self._send("CMD:START")
        self.status_str.set("RUNNING")
        self.sb_sensor.config(text="⬤ Sensor: Running", fg=self.C["C_GREEN"])

    def _stop_ranging(self):
        self._send("CMD:STOP")
        self.status_str.set("STOPPED")
        self.sb_sensor.config(text="⬤ Sensor: Stopped", fg=self.C["C_YELLOW"])

    def _test_buzzer(self):
        self._send("CMD:BUZZ_TEST")

    # ══════════════════════════════════════════
    #  ZONE / ALERT LOGIC — always uses APPLIED thresholds
    # ══════════════════════════════════════════
    def _get_zone(self, dist):
        if dist <= self.applied_d:
            return "DANGER"
        if dist <= self.applied_w:
            return "WARNING"
        if dist <= self.applied_c:
            return "CAUTION"
        return "SAFE"

    def _zone_alert(self, zone):
        return {"SAFE": "OFF", "CAUTION": "SLOW_BEEP",
                "WARNING": "FAST_BEEP", "DANGER": "CONTINUOUS"}[zone]

    def _update_all(self, dist, zone, alert, status):
        C = self.C
        self._show_distance(dist)
        zm = {"SAFE": C["C_GREEN"], "CAUTION": C["C_YELLOW"],
              "WARNING": C["C_ORANGE"], "DANGER": C["C_RED"]}
        color = zm.get(zone, C["TEXT_DIM"])
        self.dist_lbl.config(fg=color)
        self.zone_lbl.config(text=f"ZONE: {zone}", fg=color)
        self.alert_lbl.config(text=alert.replace("_", " "), fg=color)
        self.alert_canvas.itemconfig(self.alert_circle, fill=color)
        for name, (f, dot, nl, rl, ckey) in self.zone_cards.items():
            if name == zone:
                dot.config(fg=C[ckey]); nl.config(fg=C[ckey])
                f.config(highlightbackground=C[ckey])
            else:
                dot.config(fg=C["TEXT_DIM"]); nl.config(fg=C["TEXT_DIM"])
                f.config(highlightbackground=C["BORDER"])
        self.status_str.set(status)

    # ══════════════════════════════════════════
    #  DEMO MODE — uses applied thresholds too
    # ══════════════════════════════════════════
    def _toggle_demo(self):
        self.demo_mode = not self.demo_mode
        if self.demo_mode:
            self._log("Demo mode ON")
            self._demo_tick()
        else:
            self._log("Demo mode OFF")

    def _demo_tick(self):
        if not self.demo_mode:
            return
        t = time.time()
        dist = int(2000 + 1800 * math.sin(t * 0.5))
        dist = max(0, min(dist, SENSOR_MAX_MM))
        zone = self._get_zone(dist)
        alert = self._zone_alert(zone)
        self._update_all(dist, zone, alert, "RUNNING")
        self._fps_count += 1
        self.root.after(200, self._demo_tick)

    # ══════════════════════════════════════════
    #  LOG
    # ══════════════════════════════════════════
    def _log(self, msg):
        if not hasattr(self, "log_text"):
            return
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

    # ══════════════════════════════════════════
    #  TICK
    # ══════════════════════════════════════════
    def _tick(self):
        if hasattr(self, "clock_lbl"):
            self.clock_lbl.config(text=datetime.now().strftime("%d %b %Y   %H:%M:%S"))
        now = time.time()
        elapsed = now - self._last_time
        if elapsed >= 1.0:
            self.fps_str.set(f"{self._fps_count/elapsed:.1f} Hz")
            self._fps_count = 0
            self._last_time = now
        self.root.after(500, self._tick)


if __name__ == "__main__":
    root = tk.Tk()
    try:
        root.state("zoomed")
    except Exception:
        root.attributes("-zoomed", True)
    app = ProximityGUI(root)
    root.mainloop()
