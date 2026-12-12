"""Runtime configuration.

Everything the app reads at start-up lives here: where `pos_config.json` sits,
the defaults written to it on first run, and the settings the rest of the code
reads while it runs.

`pos_config.json` is created automatically next to the app the first time it
starts (next to the .exe when frozen with PyInstaller, next to the project when
run from source).

The Settings tab re-assigns settings on this module (`config.EXCEL_FILE = ...`),
so other modules must read them as `config.EXCEL_FILE` rather than importing the
value once.
"""
import json
import os
import sys

if getattr(sys, "frozen", False):
    # Running as PyInstaller EXE: config, data and tools live next to the exe.
    SCRIPT_DIR = os.path.dirname(sys.executable)
else:
    # Running from source: everything sits in the project root.
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG_FILE = os.path.join(SCRIPT_DIR, "pos_config.json")

DEFAULT_CONFIG = {
    "adb_path": os.path.join(SCRIPT_DIR, "platform-tools", "adb.exe"),
    "excel_file": os.path.join(SCRIPT_DIR, "Products.xlsx"),
    "sheet_name": "الورقة1",
    "sales_sheet_name": "Sales",
    "sumatra_path": os.path.join(SCRIPT_DIR, "SumatraPDF", "SumatraPDF.exe"),

    "arabic_font": r"C:\Windows\Fonts\arial.ttf",
    "low_stock_threshold": 5,
    "max_backups": 14,
    "scan_poll_interval_ms": 500,
    "scanner_package_contents_id": "com.gamma.scan:id/contents_text_view",
    "scanner_package_time_id": "com.gamma.scan:id/time_text_view",
    "logo_path": "",
}

def load_config():
    """Load pos_config.json, creating it with defaults on first run."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(data)
            return cfg
        except Exception:
            pass
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=4)
    except Exception:
        pass
    return DEFAULT_CONFIG.copy()


def save_config_to_disk(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)

CONFIG = load_config()

ADB = CONFIG["adb_path"]
EXCEL_FILE = CONFIG["excel_file"]
SHEET_NAME = CONFIG["sheet_name"]
SALES_SHEET_NAME = CONFIG["sales_sheet_name"]
BUYERS_SHEET_NAME = "جهات الشراء"
SUMATRA_PATH = CONFIG["sumatra_path"]
ARABIC_FONT = CONFIG["arabic_font"]
LOW_STOCK_THRESHOLD = int(CONFIG.get("low_stock_threshold", 5))
MAX_BACKUPS = int(CONFIG.get("max_backups", 14))
SCAN_POLL_INTERVAL_MS = int(CONFIG.get("scan_poll_interval_ms", 500))
SCANNER_CONTENTS_ID = CONFIG.get("scanner_package_contents_id", "com.gamma.scan:id/contents_text_view")
SCANNER_TIME_ID = CONFIG.get("scanner_package_time_id", "com.gamma.scan:id/time_text_view")
LOGO_PATH = CONFIG.get("logo_path", "")


def recompute_derived_paths():
    global EXCEL_DIR, RECEIPTS_FOLDER, BACKUPS_FOLDER, LOG_FILE
    EXCEL_DIR = os.path.dirname(EXCEL_FILE) or "."
    RECEIPTS_FOLDER = os.path.join(EXCEL_DIR, "Receipts")
    BACKUPS_FOLDER = os.path.join(EXCEL_DIR, "Backups")
    LOG_FILE = os.path.join(EXCEL_DIR, "pos_system.log")


recompute_derived_paths()
