# POS System

A Windows desktop point of sale for workshop product sales. Products, sales and
buyers live in one Excel workbook, barcodes can come from an Android phone over
ADB, and receipts are Arabic PDFs.

Python 3, Tkinter for the window, openpyxl for the workbook, reportlab for the
receipt.

## What it does

- **Sales**: scan a barcode with the phone scanner app or type it in, the product
  shows up in the cart, quantities can be edited in place, stock is checked before
  a sale can be completed. Completing a sale writes the rows to the Sales sheet,
  takes the quantities out of stock, saves the workbook and opens the receipt
  window, where the receipt can be printed on any of the configured paper sizes.
- **Products**: list, search, add, edit and delete products. Low stock is marked in
  the table and counted in the header.
- **Sales log**: every sale in the workbook, double click for its items. A sale can
  be deleted (with an option to put the quantities back in stock), and the whole
  history can be cleared behind a typed confirmation. The app attempts a backup before either action.
- **Reports**: daily sales, top products by quantity, and sales by manufacturer,
  which can be exported to a new Excel file.
- **Settings**: every path and threshold the app uses, the scanner app's UI ids
  (with a tool that reads the current phone screen and lets you pick the right
  ids), reload the workbook, re-check ADB. Saved to `pos_config.json`.
- **Receipt**: Arabic, right to left, joined letters, with the shop header, buyer,
  phone, item table, total row and signature labels. Printed silently through
  SumatraPDF to the Windows default printer.

## Requirements

- Windows. Printing uses `win32print` and SumatraPDF, and the default paths for
  ADB and SumatraPDF are Windows paths.
- Python 3.10 or newer with Tkinter (`python -m tkinter` opens a test window).
- An Android phone with a barcode scanner app and USB debugging, if you want to
  scan. Typing barcodes works without a phone.

## Setup

Run these in Windows Command Prompt from the project folder. If you already have a
`Products.xlsx`, skip the `copy` command and test against a separate copy of your data.

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy /-Y Products.example.xlsx Products.xlsx
.venv\Scripts\python.exe main.py
```

The first start writes `pos_config.json` next to `main.py` with default paths.
Open the Settings tab, point it at your `adb.exe`, `Products.xlsx`,
`SumatraPDF.exe` and an Arabic TTF font as needed, then press Save Settings.
You can dismiss the ADB startup warning and type barcodes manually. If the app was
started without a valid workbook, restart after fixing its path to start the scanner.

`Products.xlsx` has to exist before the app can load products. Copy the example
file and replace its rows with your own, keeping the headers as they are.

## Configuration

`pos_config.json` is created on first run and is rewritten by the Settings tab.
To configure before first launch, copy `pos_config.example.json` to
`pos_config.json` and replace the placeholder paths. Use absolute paths for an
installation you may launch from different folders.

| Key | Meaning |
| --- | --- |
| `adb_path` | `adb.exe` from Android platform-tools |
| `excel_file` | the workbook with products, sales and buyers |
| `sheet_name` | the products sheet (default `الورقة1`) |
| `sales_sheet_name` | the sales sheet (default `Sales`) |
| `sumatra_path` | `SumatraPDF.exe`, used to print the receipt PDF |
| `arabic_font` | a TTF with Arabic glyphs, `C:\Windows\Fonts\arial.ttf` by default |
| `low_stock_threshold` | stock at or below this is flagged as low |
| `max_backups` | how many workbook backups to keep |
| `scan_poll_interval_ms` | how often the scanner thread reads the phone screen |
| `scanner_package_contents_id` | resource id of the barcode text in the scanner app |
| `scanner_package_time_id` | resource id of the scan time in the scanner app |
| `logo_path` | optional logo, drawn on the receipt and used as the window icon |

`Receipts/`, `Backups/` and `pos_system.log` are created next to the workbook.

## The workbook

`Products.xlsx` is the whole database. Three sheets are used:

- products (`الورقة1`): `رقم الباركود`, `اسم الباركود`, `السعر`, `المخزون`,
  `جهة الصنع`
- `Sales`: `Sale ID`, `Date`, `Time`, `Buyer`, `Barcode`, `Product`,
  `Manufacturer`, `Qty`, `Price`, `Total`
- `جهات الشراء` (buyers): `جهة الشراء`, `رقم التليفون`

The products and sales sheets are checked on load, and the app rejects the workbook if
it finds a wrong header, a duplicate barcode, a negative price or non-numeric stock.
The buyers sheet and Sales sheet are created if missing.

Writes go through a temp file that replaces the real workbook, to avoid writing directly
over the workbook. The app attempts a daily backup on load and an extra backup
before deleting a sale or clearing history.

## Build a Windows executable

```
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --name POS main.py
```

When the app runs frozen it looks for `pos_config.json`, the workbook,
`platform-tools/` and `SumatraPDF/` next to `POS.exe`, so copy them into `dist/`
beside the executable. The first run there creates a fresh `pos_config.json` with
paths pointing at that folder.

The Android platform tools and SumatraPDF are separate installs and are not
shipped in this repository. Test the executable on Windows with a copy of your
workbook before using it with live data.

## Project layout

```
main.py                  entry point (python main.py)
pos/
  config.py              pos_config.json, defaults, paths, settings
  constants.py           sheet headers, paper sizes, colours, fonts
  logging_setup.py       file logger next to the workbook
  arabic.py              Arabic reshaping and the receipt font
  data_store.py          the Excel data layer: load, validate, cache, save, backups
  scanner.py             ADB checks, phone UI dump, scanner thread and queue
  receipt.py             the PDF receipt
  printing.py            win32print plus SumatraPDF
  session.py             the cart and the last sale (memory only)
  main.py                window startup, polling loops, main()
  ui/
    styles.py            ttk theme and shared widgets
    app.py               the main window, tabs and status bar
    sales_tab.py         sales tab
    products_tab.py      products tab
    sales_log_tab.py     sales log tab
    reports_tab.py       reports tab
    settings_tab.py      settings tab
```

Each tab is a mixin in its own module and `POSApp` in `ui/app.py` combines them,
so a tab's widgets and handlers stay together without one huge class body.

Two rules the code depends on:

- settings in `config` and the open workbook handles in `data_store` are
  reassigned at runtime, so other modules read them as `config.EXCEL_FILE` or
  `data_store.ws`, never as imported values.
- the scanner runs in its own thread and only puts barcodes on a queue. The Tk loop drains the
  queue and handles barcode updates.

## Known limitations

- One user on one machine. The workbook must not be open in Excel while the app
  saves.
- The scanner resource ids belong to one specific scanner app
  (`com.gamma.scan`). Use Settings, Detect IDs from Phone after changing phone or
  app.
- Printing is Windows only.
- The original receipt includes a fixed organization name and event date.
- Do not commit live workbooks, exported reports, receipts, scanner debug dumps,
  or local configuration.
