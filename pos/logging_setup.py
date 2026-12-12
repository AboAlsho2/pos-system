"""Logging: one file logger next to the workbook (`pos_system.log`)."""
import logging
import os
import sys

from . import config

os.makedirs(config.EXCEL_DIR, exist_ok=True)

logger = logging.getLogger("POS")
logger.setLevel(logging.INFO)

if not logger.handlers:
    try:
        file_handler = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
    except Exception:
        file_handler = logging.StreamHandler(sys.stdout)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    logger.addHandler(file_handler)

def log_exception(message):
    logger.exception(message)
