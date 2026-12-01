"""Dark theme: colors, fonts, ttk styles and small widget factories."""
import tkinter as tk
from tkinter import ttk

BG = "#1b1d23"
PANEL = "#23262e"
FIELD = "#2c3039"
FG = "#e6e6e6"
MUTED = "#8b919c"
ACCENT = "#2f81f7"
ACCENT_H = "#4b93fa"
OK = "#2ea043"
WARN = "#d29922"
BAD = "#f85149"
GOLD = "#e3b341"

UI_FONT = ("Segoe UI", 10)
UI_SMALL = ("Segoe UI", 9)
UI_BOLD = ("Segoe UI Semibold", 10)
TITLE_FONT = ("Segoe UI Semibold", 14)
DATA_FONT = ("Sylfaen", 10)   # covers Armenian/Cyrillic names
MONO = ("Consolas", 10)


def apply_style(root) -> ttk.Style:
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                font=DATA_FONT, rowheight=28, borderwidth=0)
    s.configure("Treeview.Heading", background=FIELD, foreground=FG, font=UI_BOLD,
                relief="flat", padding=(8, 6))
    s.map("Treeview.Heading", background=[("active", FIELD)])
    set_selection_color(s, ACCENT)
    for orient in ("Vertical", "Horizontal"):
        s.configure(f"{orient}.TScrollbar", background=FIELD, troughcolor=PANEL,
                    bordercolor=PANEL, arrowcolor=MUTED)
    s.configure("TCombobox", fieldbackground=FIELD, background=FIELD, foreground=FG,
                arrowcolor=FG, bordercolor=FIELD, lightcolor=FIELD, darkcolor=FIELD,
                insertcolor=FG, padding=4)
    s.map("TCombobox",
          fieldbackground=[("readonly", FIELD)], foreground=[("readonly", FG)],
          selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", FG)])
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.font", UI_FONT)
    s.configure("TNotebook", background=PANEL, borderwidth=0, tabmargins=0)
    s.configure("TNotebook.Tab", background=FIELD, foreground=MUTED, padding=(12, 5),
                font=UI_FONT, borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", FG)])
    s.configure("TPanedwindow", background=BG)
    s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=FIELD,
                bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)
    s.configure("TCheckbutton", background=BG, foreground=MUTED, font=UI_FONT)
    s.map("TCheckbutton", background=[("active", BG)])
    return s


def set_selection_color(style: ttk.Style, color: str):
    style.map("Treeview", background=[("selected", color)], foreground=[("selected", "white")])


def button(parent, text, cmd, primary=True, small=False, width=None):
    bg = ACCENT if primary else FIELD
    hover = ACCENT_H if primary else "#3a3f4a"
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg="white", activebackground=hover,
                  activeforeground="white", relief="flat", bd=0,
                  font=UI_SMALL if small else UI_BOLD,
                  padx=8 if small else 14, pady=2 if small else 5, cursor="hand2")
    if width:
        b.configure(width=width)
    b.bind("<Enter>", lambda e: b.configure(bg=hover) if str(b["state"]) != "disabled" else None)
    b.bind("<Leave>", lambda e: b.configure(bg=bg))
    return b


def entry(parent, var, font=UI_FONT, **kw):
    return tk.Entry(parent, textvariable=var, bg=FIELD, fg=FG, insertbackground=FG,
                    relief="flat", font=font, highlightthickness=1,
                    highlightbackground=FIELD, highlightcolor=ACCENT, **kw)


def label(parent, text, muted=True, bg=BG, font=UI_FONT, **kw):
    return tk.Label(parent, text=text, bg=bg, fg=MUTED if muted else FG, font=font, **kw)


def menu(parent):
    return tk.Menu(parent, tearoff=0, bg=FIELD, fg=FG, activebackground=ACCENT,
                   activeforeground="white", font=UI_FONT, bd=0)


def dialog(parent, title, geometry):
    w = tk.Toplevel(parent)
    w.title(title)
    w.geometry(geometry)
    w.configure(bg=BG)
    w.transient(parent)
    return w
