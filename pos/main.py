"""Application entry point: build the window, start the scanner, run the UI loop."""
import queue
import threading
import tkinter as tk

from .data_store import load_excel
from .logging_setup import log_exception
from .scanner import (
    check_adb,
    check_adb_quiet,
    scan_queue,
    scanner_thread_func,
    stop_scanner_event,
)
from .ui.app import POSApp


def poll_scan_queue(app):
    try:
        while True:
            barcode = scan_queue.get_nowait()
            if app.scan_paused:
                continue  # اتجاهل أي scan أثناء إتمام البيع
            try:
                app.process_scanned_barcode(barcode)
            except Exception:
                log_exception("Scan processing failed")
    except queue.Empty:
        pass
    finally:
        app.root.after(200, poll_scan_queue, app)

def poll_adb_status(app):
    """Periodically re-checks ADB connectivity without freezing the UI."""
    def worker():
        connected = check_adb_quiet()
        app.root.after(0, lambda: app.set_adb_status(connected))

    threading.Thread(target=worker, daemon=True).start()
    app.root.after(10000, poll_adb_status, app)

def main():
    root = tk.Tk()
    app = POSApp(root)

    if not check_adb():
        app.set_adb_status(False)
    else:
        app.set_adb_status(True)

    if not load_excel():
        root.mainloop()
        return

    app.refresh_products_table()
    app.refresh_reports()
    app.refresh_sales_log()

    scanner_thread = threading.Thread(target=scanner_thread_func, daemon=True)
    scanner_thread.start()

    root.after(200, poll_scan_queue, app)
    root.after(10000, poll_adb_status, app)

    def on_app_close():
        stop_scanner_event.set()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_app_close)

    root.mainloop()
