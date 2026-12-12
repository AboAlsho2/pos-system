"""Barcode input from the scanner app on an Android phone, over ADB.

A background thread polls the phone's UI hierarchy (`uiautomator dump`) for the
barcode the scanner app is showing, and pushes each new barcode into a queue that
the UI thread drains.
"""
import os
import queue
import subprocess
import threading
import xml.etree.ElementTree as ET
from tkinter import messagebox

from . import config
from .constants import BARCODE_FALLBACK_PATTERN, CREATE_NO_WINDOW
from .logging_setup import log_exception

scan_queue = queue.Queue()
stop_scanner_event = threading.Event()
adb_connected = False


def check_adb_quiet():
    if not os.path.exists(config.ADB):
        return False
    try:
        result = subprocess.run([config.ADB, "devices"], capture_output=True, text=True, timeout=5, creationflags=CREATE_NO_WINDOW)
    except Exception:
        return False
    return result.returncode == 0 and "device\n" in result.stdout.replace("\r\n", "\n")

def check_adb():
    """Startup-only check: safe to show dialogs since it runs on the main thread."""
    global adb_connected

    if not os.path.exists(config.ADB):
        messagebox.showerror("ADB Error", f"ADB was not found:\n\n{config.ADB}")
        adb_connected = False
        return False

    try:
        result = subprocess.run([config.ADB, "devices"], capture_output=True, text=True, timeout=5 ,creationflags=CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        messagebox.showerror("ADB Error", "ADB did not respond.")
        adb_connected = False
        return False
    except Exception as e:
        log_exception("ADB check failed")
        messagebox.showerror("ADB Error", str(e))
        adb_connected = False
        return False

    if result.returncode != 0:
        messagebox.showerror("ADB Error", result.stderr.strip())
        adb_connected = False
        return False

    adb_connected = True
    return True

def _dump_window_xml():
    """Runs uiautomator dump and returns the parsed XML root, or None on failure."""
    try:
        dump_result = subprocess.run(
            [config.ADB, "shell", "uiautomator", "dump", "/sdcard/window.xml"],
            capture_output=True,
            timeout=5,
            creationflags=CREATE_NO_WINDOW,
        )

        # uiautomator on some phones may print warnings/errors but still
        # successfully create the XML file, so don't rely only on returncode.
        if dump_result.returncode != 0:

            return None

        # Read the generated XML directly from the phone
        result = subprocess.run(
            [config.ADB, "exec-out", "cat", "/sdcard/window.xml"],
            capture_output=True,
            timeout=5,
            creationflags=CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
 
            return None

        if not result.stdout:
            return None

        try:
            return ET.fromstring(result.stdout)

        except ET.ParseError as e:
            print("Failed to parse window.xml:")
            print(e)

            # Save the raw XML locally for debugging
            try:
                with open("window_debug.xml", "wb") as f:
                    f.write(result.stdout)

                print("Raw XML saved to: window_debug.xml")
            except Exception:
                pass

            return None

    except subprocess.TimeoutExpired:
        print("uiautomator dump timed out.")
        return None

    except Exception as e:
        print(f"_dump_window_xml failed: {e}")
        return None

def get_scan_data():
    """Reads the barcode currently shown by the scanner app via UI dump.

    Primary strategy: look up the configured resource-ids (SCANNER_CONTENTS_ID /
    SCANNER_TIME_ID). If those aren't found on screen (e.g. a different phone or
    a different scanner app is being used), fall back to scanning every text node
    for something that looks like a barcode (a run of 6-20 digits).
    """
    try:
        xml_root = _dump_window_xml()
        if xml_root is None:
            return None, None

        barcode = None
        scan_time = None

        for node in xml_root.iter("node"):
            resource_id = node.attrib.get("resource-id")
            if resource_id == config.SCANNER_CONTENTS_ID:
                barcode = node.attrib.get("text")
            elif resource_id == config.SCANNER_TIME_ID:
                scan_time = node.attrib.get("text")

        if barcode:
            barcode = barcode.strip()

        # Fallback: configured resource-id not found on this screen/app -- try to
        # find *any* text on screen that looks like a barcode instead.
        if not barcode:
            for node in xml_root.iter("node"):
                text = (node.attrib.get("text") or "").strip()
                if text and BARCODE_FALLBACK_PATTERN.match(text):
                    barcode = text
                    break

        if barcode:
            return barcode, scan_time

    except Exception:
        log_exception("get_scan_data failed")
        return None, None

    return None, None

def dump_ui_elements():
    """Returns a list of (resource_id, text, class_name) for every node currently
    visible on the phone's screen. Used by the Settings 'Detect IDs' tool so the
    user can identify the right resource-id after switching phones/apps."""
    try:
        xml_root = _dump_window_xml()
        if xml_root is None:
            return []
        elements = []
        for node in xml_root.iter("node"):
            resource_id = node.attrib.get("resource-id", "")
            text = node.attrib.get("text", "")
            class_name = node.attrib.get("class", "")
            if resource_id or text:
                elements.append((resource_id, text, class_name))
        return elements
    except Exception:
        log_exception("dump_ui_elements failed")
        return []

def scanner_thread_func():

    last_barcode, last_scan_time = get_scan_data()

    while not stop_scanner_event.is_set():
        try:
            barcode, scan_time = get_scan_data()
            if barcode is not None and (barcode != last_barcode or scan_time != last_scan_time):
                last_barcode = barcode
                last_scan_time = scan_time
                scan_queue.put(barcode)
        except Exception:
            log_exception("Scanner thread error")

        stop_scanner_event.wait(config.SCAN_POLL_INTERVAL_MS / 1000)
