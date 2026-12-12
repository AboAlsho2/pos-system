"""Data layer: the Excel workbook that holds products, sales and buyers.

One workbook (`Products.xlsx` by default) is the whole database. This module owns
the openpyxl handles, the barcode -> row cache, validation of the product sheet,
the daily and manual backups, and the safe save (write to a temp file, replace
the real file, reload, rebuild the cache).

The workbook handles are re-assigned whenever a file is loaded or saved, so other
modules read them as `data_store.ws`, `data_store.sales_ws`, and so on.
"""
import glob
import os
import shutil
import tempfile
from datetime import datetime
from tkinter import messagebox

import openpyxl
from openpyxl.styles import Font, PatternFill

from . import config
from .constants import REQUIRED_PRODUCT_HEADERS, SALE_COLORS, SALES_HEADERS
from .logging_setup import log_exception, logger

wb = None
ws = None
sales_ws = None
buyers_ws = None

# barcode(str) -> row_number  -- built once, refreshed after structural changes
PRODUCT_CACHE = {}


def load_excel():
    global wb, ws, sales_ws, buyers_ws

    if not os.path.exists(config.EXCEL_FILE):
        messagebox.showerror("Excel File Error", f"Excel file was not found:\n\n{config.EXCEL_FILE}")
        return False

    try:
        wb = openpyxl.load_workbook(config.EXCEL_FILE)
    except PermissionError:
        messagebox.showerror(
            "Excel File Locked",
            "Could not open Products.xlsx.\n\nMake sure it is not being used by another program.",
        )
        return False
    except Exception as e:
        log_exception("Failed to open workbook")
        messagebox.showerror("Excel Error", f"Could not open Products.xlsx.\n\n{e}")
        return False

    if config.SHEET_NAME not in wb.sheetnames:
        messagebox.showerror("Sheet Error", f"The sheet '{config.SHEET_NAME}' was not found.")
        return False
    ws = wb[config.SHEET_NAME]

    if config.BUYERS_SHEET_NAME in wb.sheetnames:
        buyers_ws = wb[config.BUYERS_SHEET_NAME]
    else:
        buyers_ws = wb.create_sheet(config.BUYERS_SHEET_NAME)
        buyers_ws.append(["جهة الشراء"])

    if buyers_ws.cell(1, 1).value != "جهة الشراء":
        messagebox.showerror(
            "Buyers Sheet Error",
            "Column 1 in Buyers sheet must be 'جهة الشراء'."
        )
        return False

    if buyers_ws.cell(1, 2).value is None:
        buyers_ws.cell(1, 2).value = "رقم التليفون"

    for index, required_header in enumerate(REQUIRED_PRODUCT_HEADERS, start=1):
        current_header = ws.cell(1, index).value
        if current_header != required_header:
            messagebox.showerror(
                "Excel Format Error",
                f"Column {index} must be:\n'{required_header}'\n\nFound:\n'{current_header}'",
            )
            return False

    if config.SALES_SHEET_NAME in wb.sheetnames:
        sales_ws = wb[config.SALES_SHEET_NAME]
    else:
        sales_ws = wb.create_sheet(config.SALES_SHEET_NAME)
        sales_ws.append(SALES_HEADERS)

    for index, header in enumerate(SALES_HEADERS, start=1):
        current_header = sales_ws.cell(1, index).value
        if current_header != header:
            messagebox.showerror(
                "Sales Sheet Error", f"Column {index} in Sales sheet must be '{header}'."
            )
            return False

    if not validate_products():
        return False

    build_product_cache()
    maybe_backup_excel()
    return True

def validate_products():
    seen_barcodes = set()
    errors = []

    for row_number in range(2, ws.max_row + 1):
        barcode = ws.cell(row_number, 1).value
        name = ws.cell(row_number, 2).value
        price = ws.cell(row_number, 3).value
        stock = ws.cell(row_number, 4).value
        manufacturer = ws.cell(row_number, 5).value

        if barcode is None and name is None and price is None and stock is None:
            continue

        if barcode is None or not str(barcode).strip():
            errors.append(f"Row {row_number}: Barcode is empty.")
        else:
            barcode = str(barcode).strip()
            if barcode in seen_barcodes:
                errors.append(f"Row {row_number}: Duplicate barcode '{barcode}'.")
            seen_barcodes.add(barcode)

        if name is None or not str(name).strip():
            errors.append(f"Row {row_number}: Product name is empty.")

        if manufacturer is None or not str(manufacturer).strip():
             errors.append(f"Row {row_number}: Manufacturer is empty.")

        try:
            price_value = float(price)
            if price_value < 0:
                errors.append(f"Row {row_number}: Price cannot be negative.")
        except (ValueError, TypeError):
            errors.append(f"Row {row_number}: Price must be a number.")

        try:
            stock_value = int(stock)
            if stock_value < 0:
                errors.append(f"Row {row_number}: Stock cannot be negative.")
        except (ValueError, TypeError):
            errors.append(f"Row {row_number}: Stock must be an integer.")

    if errors:
        messagebox.showerror(
            "Product Data Error",
            "Problems were found in Products.xlsx:\n\n"
            + "\n".join(errors[:20])
            + ("\n\nOnly the first 20 errors are shown." if len(errors) > 20 else ""),
        )
        return False

    return True

def build_product_cache():
    """Build barcode -> row_number map once. O(1) lookups afterwards."""
    global PRODUCT_CACHE
    cache = {}
    for row_number in range(2, ws.max_row + 1):
        value = ws.cell(row_number, 1).value
        if value is None:
            continue
        barcode = str(value).strip()
        if barcode:
            cache[barcode] = row_number
    PRODUCT_CACHE = cache
    logger.info("Product cache rebuilt: %d products", len(PRODUCT_CACHE))

def find_product(barcode):
    """O(1) lookup via cache, falls back to a linear rebuild if cache is stale."""
    barcode = str(barcode).strip()

    row_number = PRODUCT_CACHE.get(barcode)

    if row_number is None or ws.cell(row_number, 1).value is None or \
            str(ws.cell(row_number, 1).value).strip() != barcode:
        build_product_cache()
        row_number = PRODUCT_CACHE.get(barcode)
        if row_number is None:
            return None

    try:

        return {
            "barcode": barcode,
            "name": str(ws.cell(row_number, 2).value).strip(),
            "price": float(ws.cell(row_number, 3).value),
            "stock": int(ws.cell(row_number, 4).value),
            "manufacturer": str(ws.cell(row_number, 5).value).strip(),
            "row": row_number,
        }
    
    except (ValueError, TypeError):
        return None

def get_all_products():
    products = []
    for barcode, row_number in sorted(PRODUCT_CACHE.items(), key=lambda kv: kv[1]):
        product = find_product(barcode)
        if product:
            products.append(product)
    return products

def get_all_buyers():

    if buyers_ws is None:
        return []

    buyers = []

    for row in buyers_ws.iter_rows(min_row=2, values_only=True):
        value = row[0]

        if value is None:
            continue

        value = str(value).strip()

        if value:
            buyers.append(value)

    return buyers

def get_buyer_phone(buyer):
    if buyers_ws is None:
        return ""
    for row in buyers_ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None and str(row[0]).strip() == buyer:
            if len(row) > 1 and row[1] is not None:
                return str(row[1]).strip()
            return ""
    return ""

def set_buyer_phone(buyer, phone):
    for row_number in range(2, buyers_ws.max_row + 1):
        value = buyers_ws.cell(row_number, 1).value
        if value is not None and str(value).strip() == buyer:
            buyers_ws.cell(row_number, 2).value = phone
            return True
    return False

def maybe_backup_excel():
    """Create at most one automatic backup per calendar day."""
    try:
        os.makedirs(config.BACKUPS_FOLDER, exist_ok=True)
        today_str = datetime.now().strftime("%Y%m%d")
        pattern = os.path.join(config.BACKUPS_FOLDER, f"Products_backup_{today_str}_*.xlsx")
        if glob.glob(pattern):
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(config.BACKUPS_FOLDER, f"Products_backup_{timestamp}.xlsx")
        shutil.copy2(config.EXCEL_FILE, backup_path)
        logger.info("Daily backup created: %s", backup_path)
        _cleanup_old_backups()
    except Exception:
        log_exception("Backup failed")

def force_backup_excel(label="manual"):
    """Create a backup right now, regardless of the daily check."""
    try:
        os.makedirs(config.BACKUPS_FOLDER, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(config.BACKUPS_FOLDER, f"Products_backup_{label}_{timestamp}.xlsx")
        shutil.copy2(config.EXCEL_FILE, backup_path)
        logger.info("Forced backup created: %s", backup_path)
        _cleanup_old_backups()
        return backup_path
    except Exception:
        log_exception("Forced backup failed")
        return None

def _cleanup_old_backups():
    all_backups = sorted(
        glob.glob(os.path.join(config.BACKUPS_FOLDER, "Products_backup_*.xlsx")),
        key=os.path.getctime,
    )
    while len(all_backups) > config.MAX_BACKUPS:
        oldest = all_backups.pop(0)
        try:
            os.remove(oldest)
            logger.info("Old backup removed: %s", oldest)
        except Exception:
            pass

def safe_save_excel():
    global wb, ws, sales_ws, buyers_ws

    temp_path = None

    try:
        # =====================================================
        # 1. Save current workbook to a temporary file
        # =====================================================

        fd, temp_path = tempfile.mkstemp(
            suffix=".xlsx",
            dir=config.EXCEL_DIR
        )
        os.close(fd)

        wb.save(temp_path)

        # =====================================================
        # 2. Close current workbook before replacing the file
        # =====================================================

        try:
            wb.close()
        except Exception:
            pass

        # =====================================================
        # 3. Replace the real Excel file
        # =====================================================

        os.replace(
            temp_path,
            config.EXCEL_FILE
        )

        temp_path = None

        # =====================================================
        # 4. Reload the newly saved workbook
        # =====================================================

        wb = openpyxl.load_workbook(
            config.EXCEL_FILE
        )

        ws = wb[config.SHEET_NAME]
        sales_ws = wb[config.SALES_SHEET_NAME]
        buyers_ws = wb[config.BUYERS_SHEET_NAME]

        # =====================================================
        # 5. Rebuild product cache
        # =====================================================

        build_product_cache()

        return True

    except Exception:
        log_exception("Failed to save Excel file")
        try:
            reload_from_disk()
        except Exception:
            log_exception("Rollback reload failed")
        return False

    finally:

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)

            except Exception:
                pass

def reload_from_disk():
    
    global wb, ws, sales_ws, buyers_ws
    wb = openpyxl.load_workbook(config.EXCEL_FILE)
    ws = wb[config.SHEET_NAME]
    sales_ws = wb[config.SALES_SHEET_NAME]
    buyers_ws = wb[config.BUYERS_SHEET_NAME]
    build_product_cache()

def get_next_sale_id():
    max_id = 0
    for row in sales_ws.iter_rows(min_row=2, values_only=True):
        sale_id = row[0]
        try:
            if sale_id is not None:
                max_id = max(max_id, int(sale_id))
        except (ValueError, TypeError):
            pass
    return max_id + 1

def format_sale_in_excel(start_row, end_row, sale_id, sale_total):
    color = SALE_COLORS[(sale_id - 1) % len(SALE_COLORS)]
    fill = PatternFill(fill_type="solid", fgColor=color)

    # Format all sale rows
    for row in range(start_row, end_row + 1):
        for column in range(1, 11):
            sales_ws.cell(row, column).fill = fill

    # Total row
    total_row = end_row + 1

    for column in range(1, 10):
        cell = sales_ws.cell(total_row, column)
        cell.value = None
        cell.fill = fill

    total_cell = sales_ws.cell(total_row, 10)
    total_cell.value = sale_total
    total_cell.fill = fill
    total_cell.font = Font(bold=True)
