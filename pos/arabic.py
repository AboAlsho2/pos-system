"""Arabic text support for PDF output.

reportlab draws text left to right and does not join Arabic letters, so Arabic
strings are reshaped with arabic_reshaper and reordered with python-bidi before
they are drawn. Both steps need a TTF that actually contains Arabic glyphs.
"""
import os

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from . import config
from .logging_setup import log_exception, logger

def register_arabic_font(force=False):
    if not force and "ArialArabic" in pdfmetrics.getRegisteredFontNames():
        return True
    if not os.path.exists(config.ARABIC_FONT):
        logger.warning("Arabic font not found at: %s", config.ARABIC_FONT)
        return False
    try:
        pdfmetrics.registerFont(TTFont("ArialArabic", config.ARABIC_FONT))
        return True
    except Exception:
        log_exception("Failed to register Arabic font")
        return False


ARABIC_FONT_OK = register_arabic_font()


def ar(text):
    """Reshape + reorder Arabic text for correct RTL rendering in PDF."""
    text = str(text)
    try:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text
