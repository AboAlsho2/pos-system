"""ttk theme, colour palette and the small widget helpers every tab uses."""
import tkinter as tk
from tkinter import ttk

from ..constants import (
    COLOR_BG,
    COLOR_BORDER,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_DANGER_DARK,
    COLOR_HEADER_BG,
    COLOR_HEADER_TEXT,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_PRIMARY_DARK,
    COLOR_SUCCESS,
    COLOR_SUCCESS_DARK,
    COLOR_TEXT,
    COLOR_WARNING,
    FONT_FAMILY,
    F_BIG,
    F_BODY,
    F_BODY_BOLD,
    F_SMALL,
    F_SUBTITLE,
    F_TITLE,
)


def setup_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    root.configure(bg=COLOR_BG)

    style.configure("TFrame", background=COLOR_BG)
    style.configure("Card.TFrame", background=COLOR_CARD, relief="flat")

    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=F_BODY)
    style.configure("Card.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=F_BODY)
    style.configure("Muted.TLabel", background=COLOR_CARD, foreground=COLOR_MUTED, font=F_SMALL)
    style.configure("Title.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_HEADER_TEXT, font=F_TITLE)
    style.configure("Subtitle.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=F_SUBTITLE)
    style.configure("Big.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=F_BIG)
    style.configure("Total.TLabel", background=COLOR_CARD, foreground=COLOR_PRIMARY_DARK, font=(FONT_FAMILY, 22, "bold"))
    style.configure("Header.TFrame", background=COLOR_HEADER_BG)
    style.configure("StatusBar.TFrame", background=COLOR_HEADER_BG)
    style.configure("StatusBar.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_HEADER_TEXT, font=F_SMALL)
    style.configure("Warning.TLabel", background=COLOR_HEADER_BG, foreground=COLOR_WARNING, font=(FONT_FAMILY, 9, "bold"))

    style.configure("TNotebook", background=COLOR_BG, borderwidth=0)
    style.configure("TNotebook.Tab", font=F_BODY_BOLD, padding=(16, 10),
                    background=COLOR_BG, foreground=COLOR_MUTED)
    style.map("TNotebook.Tab",
              background=[("selected", COLOR_CARD)],
              foreground=[("selected", COLOR_PRIMARY_DARK)])

    def _button_style(name, bg, bg_active, fg="#FFFFFF"):
        style.configure(name, font=F_BODY_BOLD, padding=(14, 10),
                         background=bg, foreground=fg, borderwidth=0, focusthickness=0)
        style.map(name, background=[("active", bg_active), ("disabled", COLOR_BORDER)])

    _button_style("Primary.TButton", COLOR_PRIMARY, COLOR_PRIMARY_DARK)
    _button_style("Success.TButton", COLOR_SUCCESS, COLOR_SUCCESS_DARK)
    _button_style("Danger.TButton", COLOR_DANGER, COLOR_DANGER_DARK)
    _button_style("Muted.TButton", "#94A3B8", "#64748B")

    style.configure("Treeview", background=COLOR_CARD, fieldbackground=COLOR_CARD,
                     foreground=COLOR_TEXT, rowheight=30, font=F_BODY, borderwidth=0)
    style.configure("Treeview.Heading", font=F_BODY_BOLD, background=COLOR_HEADER_BG,
                     foreground=COLOR_HEADER_TEXT, relief="flat")
    style.map("Treeview.Heading", background=[("active", COLOR_HEADER_BG)])
    style.map("Treeview", background=[("selected", COLOR_PRIMARY)], foreground=[("selected", "#FFFFFF")])

    style.configure("TEntry", padding=6, fieldbackground="#FFFFFF")
    style.configure("TCombobox", padding=6)

    return style

def card_frame(parent, **kwargs):
    frame = tk.Frame(parent, bg=COLOR_CARD, highlightbackground=COLOR_BORDER,
                      highlightthickness=1, bd=0, **kwargs)
    return frame
