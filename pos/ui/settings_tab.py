"""Settings tab: paths, thresholds, scanner resource ids, reload and re-check."""
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import arabic, config
from ..arabic import register_arabic_font
from ..config import recompute_derived_paths, save_config_to_disk
from ..constants import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_MUTED,
    COLOR_SUCCESS_DARK,
    COLOR_TEXT,
    F_BODY,
    F_BODY_BOLD,
    F_SMALL,
    F_SUBTITLE,
)
from ..data_store import load_excel
from ..logging_setup import log_exception
from ..scanner import check_adb_quiet, dump_ui_elements
from .styles import card_frame


class SettingsTabMixin:
    def _build_settings_tab(self):
        container = ttk.Frame(self.settings_tab)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        # =========================
        # Scrollable area
        # =========================
        scroll_container = tk.Frame(container, bg=COLOR_CARD)
        scroll_container.pack(fill="both", expand=True)

        canvas = tk.Canvas(
            scroll_container,
            bg=COLOR_CARD,
            highlightthickness=0,
            bd=0
        )
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            scroll_container,
            orient="vertical",
            command=canvas.yview
        )
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        # Frame that contains all settings
        scroll_frame = tk.Frame(canvas, bg=COLOR_CARD)

        canvas_window = canvas.create_window(
            (0, 0),
            window=scroll_frame,
            anchor="nw"
        )

        # Update scroll region whenever content size changes
        def update_scroll_region(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        scroll_frame.bind("<Configure>", update_scroll_region)

        # Make the inner frame width equal to the canvas width
        def update_canvas_width(event):
            canvas.itemconfig(canvas_window, width=event.width)

        canvas.bind("<Configure>", update_canvas_width)

        # =========================
        # Mouse wheel
        # =========================
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", on_mousewheel)

        # =========================
        # Card
        # =========================
        card = card_frame(scroll_frame)
        card.pack(fill="both", expand=True)

        header = tk.Frame(card, bg=COLOR_CARD)
        header.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(
            header,
            text="Settings",
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
            font=F_SUBTITLE
        ).pack(side="left")

        self.settings_vars = {}

        def add_setting_row(key, label_text, browse_type=None):
            row = tk.Frame(card, bg=COLOR_CARD)
            row.pack(fill="x", padx=16, pady=6)

            tk.Label(
                row,
                text=label_text,
                width=24,
                anchor="w",
                bg=COLOR_CARD,
                fg=COLOR_TEXT,
                font=F_BODY_BOLD
            ).pack(side="left")

            var = tk.StringVar(value=str(config.CONFIG.get(key, "")))

            entry = ttk.Entry(
                row,
                textvariable=var,
                font=F_BODY
            )

            entry.pack(
                side="left",
                fill="x",
                expand=True,
                padx=(8, 8),
                ipady=3
            )

            self.settings_vars[key] = var

            if browse_type:

                def browse():
                    filetypes_map = {
                        "exe": [
                            ("Executable", "*.exe"),
                            ("All files", "*.*")
                        ],
                        "xlsx": [
                            ("Excel files", "*.xlsx"),
                            ("All files", "*.*")
                        ],
                        "font": [
                            ("Font files", "*.ttf"),
                            ("All files", "*.*")
                        ],
                        "image": [
                            ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                            ("All files", "*.*")
                        ],
                    }

                    path = filedialog.askopenfilename(
                        title=f"Select {label_text}",
                        filetypes=filetypes_map.get(
                            browse_type,
                            [("All files", "*.*")]
                        ),
                    )

                    if path:
                        var.set(path)

                ttk.Button(
                    row,
                    text="Browse...",
                    style="Muted.TButton",
                    command=browse
                ).pack(side="left")

        # =========================
        # Settings
        # =========================

        add_setting_row(
            "adb_path",
            "ADB Path (adb.exe)",
            "exe"
        )

        add_setting_row(
            "excel_file",
            "Excel File (Products.xlsx)",
            "xlsx"
        )

        add_setting_row(
            "sheet_name",
            "Products Sheet Name"
        )

        add_setting_row(
            "sales_sheet_name",
            "Sales Sheet Name"
        )

        add_setting_row(
            "sumatra_path",
            "SumatraPDF Path",
            "exe"
        )

        add_setting_row(
            "arabic_font",
            "Arabic Font (.ttf)",
            "font"
        )

        add_setting_row(
            "low_stock_threshold",
            "Low Stock Threshold"
        )

        add_setting_row(
            "max_backups",
            "Max Backups to Keep"
        )

        add_setting_row(
            "scan_poll_interval_ms",
            "Scanner Poll Interval (ms)"
        )

        add_setting_row(
            "logo_path",
            "Company Logo (image)",
            "image"
        )

        # =========================
        # Scanner resource IDs
        # =========================

        scanner_header = tk.Frame(
            card,
            bg=COLOR_CARD
        )

        scanner_header.pack(
            fill="x",
            padx=16,
            pady=(14, 2)
        )

        tk.Label(
            scanner_header,
            text="Scanner App IDs (only needed if the phone/app changes)",
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=F_SMALL
        ).pack(side="left")

        add_setting_row(
            "scanner_package_contents_id",
            "Barcode Resource ID"
        )

        add_setting_row(
            "scanner_package_time_id",
            "Time Resource ID"
        )

        detect_row = tk.Frame(
            card,
            bg=COLOR_CARD
        )

        detect_row.pack(
            fill="x",
            padx=16,
            pady=(0, 6)
        )

        ttk.Button(
            detect_row,
            text="🔍 Detect IDs from Phone",
            style="Primary.TButton",
            command=self.detect_scanner_ids
        ).pack(side="left")

        tk.Label(
            detect_row,
            text="  Open the scanner app on the phone, scan one barcode, then click this.",
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=F_SMALL,
        ).pack(side="left")

        self.settings_status_label = tk.Label(
            card,
            text="",
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=F_SMALL
        )

        self.settings_status_label.pack(
            pady=(8, 0)
        )

        # =========================
        # Buttons
        # =========================

        buttons = tk.Frame(
            card,
            bg=COLOR_CARD
        )

        buttons.pack(
            pady=16
        )

        ttk.Button(
            buttons,
            text="💾 Save Settings",
            style="Success.TButton",
            command=self.save_settings
        ).pack(side="left", padx=8)

        ttk.Button(
            buttons,
            text="↻ Reload Excel Now",
            style="Primary.TButton",
            command=self.reload_excel_now
        ).pack(side="left", padx=8)

        ttk.Button(
            buttons,
            text="Re-check ADB",
            style="Muted.TButton",
            command=self.recheck_adb_now
        ).pack(side="left", padx=8)

        # =========================
        # Note
        # =========================

        tk.Label(
            card,
            text=(
                "Note: after changing the Excel file path, click "
                "'Reload Excel Now' (or restart the app) for it to take effect. "
                "The logo needs a PNG/GIF file to also show as the window icon "
                "(any image works on the receipt)."
            ),
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=F_SMALL,
            wraplength=760,
            justify="left",
        ).pack(
            padx=16,
            pady=(0, 16)
        )

    def detect_scanner_ids(self):
        self.settings_status_label.config(text="Reading current screen from phone...", fg=COLOR_MUTED)

        def worker():
            elements = dump_ui_elements()
            self.root.after(0, lambda: self._show_detect_popup(elements))

        threading.Thread(target=worker, daemon=True).start()

    def _show_detect_popup(self, elements):
        self.settings_status_label.config(text="", fg=COLOR_MUTED)

        if not elements:
            messagebox.showwarning(
                "Detect IDs",
                "Could not read the phone screen.\n\nMake sure:\n"
                "- The phone is connected via USB with USB debugging enabled.\n"
                "- The scanner app is open and showing a scanned barcode on screen.",
            )
            return

        popup = tk.Toplevel(self.root)
        popup.title("Detected Screen Elements")
        popup.geometry("680x460")
        popup.configure(bg=COLOR_BG)
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="Select the row that shows the BARCODE, then click 'Use as Barcode ID'.\n"
                 "Select the row that shows the TIME, then click 'Use as Time ID'.\n"
                 "If the phone screen changes, click 'Refresh' to read it again.",
            bg=COLOR_BG, fg=COLOR_TEXT, font=F_SMALL, justify="left", wraplength=640,
        ).pack(padx=12, pady=(12, 8), anchor="w")

        tree = ttk.Treeview(popup, columns=("id", "text", "class"), show="headings", height=14)
        for col, w in [("id", 320), ("text", 180), ("class", 160)]:
            tree.heading(col, text=col.capitalize())
            tree.column(col, width=w, anchor="w")
        tree.pack(fill="both", expand=True, padx=12)

        def populate(items):
            for row_id in tree.get_children():
                tree.delete(row_id)
            for resource_id, text, class_name in items:
                tree.insert("", "end", values=(resource_id, text, class_name))

        populate(elements)

        def refresh():
            def worker():
                new_elements = dump_ui_elements()
                popup.after(0, lambda: populate(new_elements))
            threading.Thread(target=worker, daemon=True).start()

        def use_as(field_key, field_label):
            selected = tree.selection()
            if not selected:
                messagebox.showinfo("Detect IDs", "Select a row first.", parent=popup)
                return
            resource_id = tree.item(selected[0], "values")[0]
            if not resource_id:
                messagebox.showwarning("Detect IDs", "This row has no resource-id.", parent=popup)
                return
            self.settings_vars[field_key].set(resource_id)
            messagebox.showinfo("Detect IDs", f"{field_label} set to:\n{resource_id}", parent=popup)

        buttons = tk.Frame(popup, bg=COLOR_BG)
        buttons.pack(pady=10)
        ttk.Button(buttons, text="↻ Refresh", style="Muted.TButton", command=refresh).pack(side="left", padx=6)
        ttk.Button(buttons, text="Use as Barcode ID", style="Primary.TButton",
                   command=lambda: use_as("scanner_package_contents_id", "Barcode Resource ID")).pack(side="left", padx=6)
        ttk.Button(buttons, text="Use as Time ID", style="Primary.TButton",
                   command=lambda: use_as("scanner_package_time_id", "Time Resource ID")).pack(side="left", padx=6)
        ttk.Button(buttons, text="Close", style="Muted.TButton", command=popup.destroy).pack(side="left", padx=6)

    def save_settings(self):

        new_values = {k: v.get().strip() for k, v in self.settings_vars.items()}

        if not new_values["excel_file"]:
            messagebox.showerror("Settings", "Excel File path cannot be empty.")
            return
        if not new_values["adb_path"]:
            messagebox.showerror("Settings", "ADB Path cannot be empty.")
            return

        try:
            low_stock = int(new_values["low_stock_threshold"])
            max_backups = int(new_values["max_backups"])
            poll_ms = int(new_values["scan_poll_interval_ms"])
            if low_stock < 0 or max_backups < 1 or poll_ms < 100:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Settings",
                "Low Stock Threshold must be 0 or more, Max Backups at least 1, "
                "and Poll Interval at least 100 (ms).",
            )
            return

        config.CONFIG.update(new_values)
        config.CONFIG["low_stock_threshold"] = low_stock
        config.CONFIG["max_backups"] = max_backups
        config.CONFIG["scan_poll_interval_ms"] = poll_ms

        try:
            save_config_to_disk(config.CONFIG)
        except Exception as e:
            log_exception("Failed to save config")
            messagebox.showerror("Settings", f"Could not save settings file.\n\n{e}")
            return

        config.ADB = new_values["adb_path"]
        config.EXCEL_FILE = new_values["excel_file"]
        config.SHEET_NAME = new_values["sheet_name"]
        config.SALES_SHEET_NAME = new_values["sales_sheet_name"]
        config.SUMATRA_PATH = new_values["sumatra_path"]
        config.ARABIC_FONT = new_values["arabic_font"]
        config.LOW_STOCK_THRESHOLD = low_stock
        config.MAX_BACKUPS = max_backups
        config.SCAN_POLL_INTERVAL_MS = poll_ms
        config.SCANNER_CONTENTS_ID = new_values.get("scanner_package_contents_id", config.SCANNER_CONTENTS_ID)
        config.SCANNER_TIME_ID = new_values.get("scanner_package_time_id", config.SCANNER_TIME_ID)
        config.LOGO_PATH = new_values.get("logo_path", config.LOGO_PATH)

        recompute_derived_paths()
        arabic.ARABIC_FONT_OK = register_arabic_font(force=True)
        self._apply_logo()

        self.settings_status_label.config(
            text="Settings saved. Click 'Reload Excel Now' if you changed the Excel path.",
            fg=COLOR_SUCCESS_DARK,
        )
        self.update_low_stock_badge()
        messagebox.showinfo("Settings", "Settings saved successfully.")

    def reload_excel_now(self):
        ok = load_excel()
        if ok:
            self.refresh_products_table()
            self.refresh_reports()
            self.refresh_sales_log()
            self.update_low_stock_badge()
            self.settings_status_label.config(text="Excel reloaded successfully.", fg=COLOR_SUCCESS_DARK)
            self.set_status("Excel file reloaded.")
        else:
            self.settings_status_label.config(text="Failed to reload Excel. See the error dialog.", fg=COLOR_DANGER)

    def recheck_adb_now(self):
        self.settings_status_label.config(text="Checking ADB connection...", fg=COLOR_MUTED)

        def worker():
            connected = check_adb_quiet()
            self.root.after(0, lambda: self._on_adb_recheck_done(connected))

        threading.Thread(target=worker, daemon=True).start()

    def _on_adb_recheck_done(self, connected):
        self.set_adb_status(connected)
        if connected:
            self.settings_status_label.config(text="ADB is connected.", fg=COLOR_SUCCESS_DARK)
        else:
            self.settings_status_label.config(
                text="ADB is NOT connected. Check the ADB path and USB connection.", fg=COLOR_DANGER
            )
