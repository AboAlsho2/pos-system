"""Printing a receipt PDF.

`win32print` gives us the Windows default printer, and SumatraPDF does the actual
silent print of the generated PDF.
"""
import os
import subprocess
from tkinter import messagebox

try:
    import win32print
    HAS_WIN32PRINT = True
except ImportError:
    HAS_WIN32PRINT = False

from . import config
from .constants import CREATE_NO_WINDOW
from .logging_setup import logger


def print_pdf(file_path):
    if not HAS_WIN32PRINT:
        raise RuntimeError("win32print module is not available on this system.")

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF not found:\n{file_path}")

    if not os.path.exists(config.SUMATRA_PATH):
        raise FileNotFoundError(f"SumatraPDF not found:\n{config.SUMATRA_PATH}")

    printer_name = win32print.GetDefaultPrinter()
    logger.info("Printing %s to %s", file_path, printer_name)

    result = subprocess.run(
        [config.SUMATRA_PATH, "-print-to", printer_name, "-silent", file_path],
        capture_output=True, text=True, timeout=30, creationflags=CREATE_NO_WINDOW
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"SumatraPDF failed to print.\n\nReturn code: {result.returncode}\nError: {result.stderr}"
        )
    return True

def print_receipt(file_path):

    print("=== print_receipt called ===")
    print("File:", file_path)
    print("Exists:", os.path.exists(file_path))

    if not os.path.exists(file_path):
        return False

    try:
        result = print_pdf(file_path)

        print("print_pdf returned:", repr(result))

        if result is True:
            return True

        messagebox.showerror(
            "Printing Debug",
            f"print_pdf returned:\n\n{repr(result)}"
        )

        return False

    except Exception as e:
        print("PRINT EXCEPTION:", repr(e))

        messagebox.showerror(
            "Printing Error",
            f"{type(e).__name__}\n\n{e}"
        )

        return False
