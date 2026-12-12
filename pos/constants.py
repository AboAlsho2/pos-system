"""Fixed values shared by the data layer, the scanner, the receipt and the UI."""
import re
import subprocess
import sys

if sys.platform == "win32":
    # Keeps ADB and SumatraPDF from flashing a console window.
    CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW
else:
    CREATE_NO_WINDOW = 0

REQUIRED_PRODUCT_HEADERS = [
    "رقم الباركود",
    "اسم الباركود",
    "السعر",
    "المخزون",
    "جهة الصنع"
]

SALES_HEADERS = ["Sale ID", "Date", "Time","Buyer", "Barcode", "Product","Manufacturer", "Qty", "Price", "Total"]

PAPER_SIZES = {
    "58 mm Thermal": (58, 200),
    "80 mm Thermal": (80, 200),
    "A6": (105, 148),
    "A5": (148, 210),
    "A4": (210, 297),
}

SALE_COLORS = ["DDEBF7", "E2F0D9", "FFF2CC", "FCE4D6", "E4DFEC"]

# A barcode almost always shows up on screen as a run of digits this long.
# Used as a fallback whenever the configured resource-id can't be found
# (e.g. after switching to a different phone / scanner app).
BARCODE_FALLBACK_PATTERN = re.compile(r"^\d{6,20}$")


# Color palette / fonts (professional UI)
COLOR_BG = "#F1F5F9"
COLOR_CARD = "#FFFFFF"
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_DARK = "#1D4ED8"
COLOR_SUCCESS = "#16A34A"
COLOR_SUCCESS_DARK = "#15803D"
COLOR_DANGER = "#DC2626"
COLOR_DANGER_DARK = "#B91C1C"
COLOR_WARNING = "#F59E0B"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#64748B"
COLOR_BORDER = "#E2E8F0"
COLOR_HEADER_BG = "#1E293B"
COLOR_HEADER_TEXT = "#F8FAFC"

FONT_FAMILY = "Segoe UI"
F_TITLE = (FONT_FAMILY, 20, "bold")
F_SUBTITLE = (FONT_FAMILY, 12, "bold")
F_BODY = (FONT_FAMILY, 11)
F_BODY_BOLD = (FONT_FAMILY, 11, "bold")
F_BIG = (FONT_FAMILY, 15, "bold")
F_SMALL = (FONT_FAMILY, 9)
