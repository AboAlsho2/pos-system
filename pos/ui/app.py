"""The main window: header, tab bar, status bar.

Each tab is built by its own mixin in this package (`sales_tab`, `products_tab`,
`sales_log_tab`, `reports_tab`, `settings_tab`); `POSApp` below only ties them
together, so every widget created by a tab stays available to the others.
"""
import os

import tkinter as tk
from tkinter import ttk

from .. import config
from ..constants import (
    COLOR_DANGER,
    COLOR_HEADER_BG,
    COLOR_HEADER_TEXT,
    COLOR_WARNING,
    FONT_FAMILY,
    F_SMALL,
    F_TITLE,
)
from ..logging_setup import log_exception
from .products_tab import ProductsTabMixin
from .reports_tab import ReportsTabMixin
from .sales_log_tab import SalesLogTabMixin
from .sales_tab import SalesTabMixin
from .settings_tab import SettingsTabMixin
from .styles import setup_styles


class POSApp(SalesTabMixin, ProductsTabMixin, SalesLogTabMixin, ReportsTabMixin, SettingsTabMixin):
    def __init__(self, root):
        self.root = root
        self.scan_paused = False
        self.root.title("SCANNING SYSTEM - Enhanced Edition")
        self.root.geometry("1200x800")
        self.root.minsize(1020, 700)
        self.style = setup_styles(root)

        self._build_header()
        self._build_notebook()
        self._build_status_bar()
        self._apply_logo()

        self.refresh_products_table()
        self.refresh_reports()
        self.refresh_sales_log()
        self.update_low_stock_badge()

        self.root.bind("<Delete>", self._on_delete_key)

    def _apply_logo(self):
        """Sets the app window icon from LOGO_PATH, if a usable image is set.

        Only PNG/GIF/PPM work here (Tk's built-in PhotoImage) -- JPG needs Pillow.
        This never raises; if it fails, the app just keeps the default icon.
        """
        if config.LOGO_PATH and os.path.exists(config.LOGO_PATH):
            try:
                icon_img = tk.PhotoImage(file=config.LOGO_PATH)
                self.root.iconphoto(True, icon_img)
                self._logo_icon_ref = icon_img  # keep a reference alive
            except Exception:
                log_exception("Failed to set app icon from logo")

    def _build_header(self):
        header = tk.Frame(self.root, bg=COLOR_HEADER_BG, height=64)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title = tk.Label(header, text="🧾  SCANNING SYSTEM", bg=COLOR_HEADER_BG,
                          fg=COLOR_HEADER_TEXT, font=F_TITLE)
        title.pack(side="left", padx=24)

        self.low_stock_label = tk.Label(header, text="", bg=COLOR_HEADER_BG,
                                         fg=COLOR_WARNING, font=(FONT_FAMILY, 10, "bold"))
        self.low_stock_label.pack(side="right", padx=24)

    def _build_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(14, 6))

        self.sales_tab = ttk.Frame(self.notebook, style="TFrame")
        self.products_tab = ttk.Frame(self.notebook, style="TFrame")
        self.saleslog_tab = ttk.Frame(self.notebook, style="TFrame")
        self.reports_tab = ttk.Frame(self.notebook, style="TFrame")
        self.settings_tab = ttk.Frame(self.notebook, style="TFrame")

        self.notebook.add(self.sales_tab, text="🛒  Sales")
        self.notebook.add(self.products_tab, text="📦  Products")
        self.notebook.add(self.saleslog_tab, text="🧾  Sales Log")
        self.notebook.add(self.reports_tab, text="📊  Reports")
        self.notebook.add(self.settings_tab, text="⚙  Settings")

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._build_sales_tab()
        self._build_products_tab()
        self._build_sales_log_tab()
        self._build_reports_tab()
        self._build_settings_tab()

    def _on_tab_changed(self, event):
        tab_text = self.notebook.tab(self.notebook.select(), "text")
        if "Products" in tab_text:
            self.refresh_products_table()
        elif "Sales Log" in tab_text:
            self.refresh_sales_log()
        elif "Reports" in tab_text:
            self.refresh_reports()

    def _build_status_bar(self):
        bar = tk.Frame(self.root, bg=COLOR_HEADER_BG, height=32)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self.status_label = tk.Label(bar, text="Waiting for scan...", bg=COLOR_HEADER_BG,
                                      fg=COLOR_HEADER_TEXT, font=F_SMALL, anchor="w")
        self.status_label.pack(side="left", padx=14)

        self.adb_status_label = tk.Label(bar, text="ADB: checking...", bg=COLOR_HEADER_BG,
                                          fg=COLOR_WARNING, font=F_SMALL)
        self.adb_status_label.pack(side="right", padx=14)

    def set_status(self, text):
        self.status_label.config(text=text)

    def set_adb_status(self, connected):
        if connected:
            self.adb_status_label.config(text="ADB: Connected ✔", fg="#22C55E")
        else:
            self.adb_status_label.config(text="ADB: Disconnected ✘", fg=COLOR_DANGER)

    def _on_delete_key(self, event):
        # لو المستخدم بيكتب في خانة، Delete يمسح حرف بس
        if isinstance(self.root.focus_get(), (tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        self.remove_selected()
