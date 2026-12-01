"""'Export' dialog: choose which OUs and columns, then save as .xlsx / .csv / .json."""
import os
import re
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..core.export_columns import COLUMNS, DEFAULT_KEYS, build_table
from ..services.export_service import export_table, FILE_TYPES, EXTENSIONS
from . import theme as t

SCOPES = [("all", "All loaded OUs"), ("visible", "Visible in the list (current filter)"), ("selected", "Selected OUs")]


def open_file(path):
    try:
        os.startfile(path)  # Windows only
    except Exception as ex:
        messagebox.showerror("Open failed", str(ex))


class ExportDialog:
    def __init__(self, app, scope="all"):
        self.app = app
        counts = {"all": len(app.rows), "visible": len(app.visible_items()), "selected": len(app.selected_guids())}
        if counts.get(scope, 0) == 0:
            scope = "all"

        w = self.win = t.dialog(app, "Export OUs", "520x620")
        w.resizable(False, True)

        # ---- scope ----
        t.label(w, "What to export", muted=False, font=t.UI_BOLD).pack(anchor="w", padx=16, pady=(14, 4))
        self.scope = tk.StringVar(value=scope)
        for key, text in SCOPES:
            rb = tk.Radiobutton(w, text=f"{text}  ({counts[key]})", variable=self.scope, value=key,
                                bg=t.BG, fg=t.FG, selectcolor=t.FIELD, activebackground=t.BG,
                                activeforeground=t.FG, font=t.UI_FONT, anchor="w",
                                state="normal" if counts[key] else "disabled")
            rb.pack(anchor="w", padx=24)

        # ---- columns ----
        head = tk.Frame(w, bg=t.BG)
        head.pack(fill="x", padx=16, pady=(14, 4))
        t.label(head, "Columns", muted=False, font=t.UI_BOLD).pack(side="left")
        t.button(head, "None", lambda: self._set_all(False), primary=False, small=True).pack(side="right")
        t.button(head, "All", lambda: self._set_all(True), primary=False, small=True).pack(side="right", padx=6)

        box = tk.Frame(w, bg=t.PANEL)
        box.pack(fill="both", expand=True, padx=16)
        saved = app.settings.get("export_columns") or DEFAULT_KEYS
        self.col_vars = {}
        for i, (key, header, _) in enumerate(COLUMNS):
            v = tk.BooleanVar(value=key in saved)
            cb = tk.Checkbutton(box, text=header, variable=v, bg=t.PANEL, fg=t.FG, selectcolor=t.FIELD,
                                activebackground=t.PANEL, activeforeground=t.FG, font=t.UI_FONT, anchor="w")
            cb.grid(row=i // 2, column=i % 2, sticky="w", padx=10, pady=2)
            self.col_vars[key] = v
        if app.counts_state != "done":
            t.label(box, "Counts are empty until they are loaded.", bg=t.PANEL, font=t.UI_SMALL).grid(
                row=len(COLUMNS) // 2 + 1, column=0, columnspan=2, sticky="w", padx=10, pady=(6, 8))

        # ---- file type ----
        ft = tk.Frame(w, bg=t.BG)
        ft.pack(fill="x", padx=16, pady=(14, 4))
        t.label(ft, "File type", muted=False, font=t.UI_BOLD).pack(side="left")
        self.type_cb = ttk.Combobox(ft, values=[f"{n} ({p[1:]})" for n, p in FILE_TYPES],
                                    state="readonly", width=24, font=t.UI_FONT)
        saved_ext = app.settings.get("export_type") or ".xlsx"
        self.type_cb.current(EXTENSIONS.index(saved_ext) if saved_ext in EXTENSIONS else 0)
        self.type_cb.pack(side="left", padx=10)

        self.open_after = tk.BooleanVar(value=True)
        tk.Checkbutton(w, text="Open the file after export", variable=self.open_after, bg=t.BG, fg=t.MUTED,
                       selectcolor=t.FIELD, activebackground=t.BG, activeforeground=t.FG,
                       font=t.UI_FONT).pack(anchor="w", padx=12, pady=(6, 0))

        # ---- buttons ----
        bar = tk.Frame(w, bg=t.BG)
        bar.pack(fill="x", padx=16, pady=14)
        t.button(bar, "Cancel", w.destroy, primary=False).pack(side="right")
        t.button(bar, "⬇  Export…", self.export).pack(side="right", padx=6)
        w.bind("<Return>", lambda e: self.export())
        w.bind("<Escape>", lambda e: w.destroy())

    def _set_all(self, state):
        for v in self.col_vars.values():
            v.set(state)

    def _items(self):
        scope = self.scope.get()
        if scope == "selected":
            return [(g, self.app.rows[g]) for g in self.app.selected_guids()]
        if scope == "visible":
            return self.app.visible_items()
        return self.app.all_items()

    def export(self):
        keys = [k for k, _, _ in COLUMNS if self.col_vars[k].get()]
        if not keys:
            messagebox.showwarning("Export", "Choose at least one column.", parent=self.win)
            return
        items = self._items()
        if not items:
            messagebox.showwarning("Export", "Nothing to export.", parent=self.win)
            return

        ext = EXTENSIONS[max(self.type_cb.current(), 0)]
        base_name = re.sub(r'[\\/:*?"<>|]', "_", self._base_label())
        initial = f"OU_GUIDs_{base_name}_{time.strftime('%Y-%m-%d')}{ext}"
        types = [FILE_TYPES[EXTENSIONS.index(ext)]] + [f for f in FILE_TYPES if f[1][1:] != ext]
        path = filedialog.asksaveasfilename(
            parent=self.win, title="Export OUs", defaultextension=ext, initialfile=initial,
            initialdir=self.app.settings.get("export_dir") or os.path.expanduser("~"), filetypes=types)
        if not path:
            return

        headers, rows = build_table(keys, items)
        try:
            path = export_table(path, headers, rows, sheet_name="OUs")
        except Exception as ex:
            messagebox.showerror("Export failed", str(ex), parent=self.win)
            return

        s = self.app.settings
        s["export_columns"] = keys
        s["export_type"] = os.path.splitext(path)[1].lower()
        s["export_dir"] = os.path.dirname(path)
        s.save()
        self.app.status.set(f"Exported {len(rows)} OU(s) to {path}")
        self.app.show_toast(f"⬇  {len(rows)} OU(s) exported")
        self.win.destroy()
        if self.open_after.get():
            open_file(path)

    def _base_label(self):
        """First RDN of the loaded base, e.g. 'Branches' from OU=Branches,DC=..."""
        base = self.app.loaded_base or "export"
        first = base.split(",", 1)[0]
        return first.split("=", 1)[-1] or "export"
