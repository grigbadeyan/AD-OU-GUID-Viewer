"""Bottom panel: selected OU in every GUID format, name, DN and info."""
import tkinter as tk

from ..config import FORMAT_SHORT
from ..core.guid import fmt_guid
from . import theme as t


class DetailsPanel(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=t.PANEL)
        self.app = app

        left = tk.Frame(self, bg=t.PANEL)
        left.pack(side="left", fill="both", expand=True, padx=(12, 6), pady=8)
        self.title_lbl = tk.Label(left, text="Selected OU", bg=t.PANEL, fg=t.FG, font=t.UI_BOLD, anchor="w")
        self.title_lbl.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))

        self.fmt_vars = [tk.StringVar() for _ in FORMAT_SHORT]
        self.name_var, self.dn_var = tk.StringVar(), tk.StringVar()
        rows = [(FORMAT_SHORT[i], t.MONO, self.fmt_vars[i], f"GUID ({FORMAT_SHORT[i]})", i == 0)
                for i in range(len(FORMAT_SHORT))]
        rows += [("Name", t.DATA_FONT, self.name_var, "Name", False),
                 ("DN", t.DATA_FONT, self.dn_var, "DN", False)]
        for r, (text, font, var, copy_label, primary) in enumerate(rows, start=1):
            tk.Label(left, text=text, bg=t.PANEL, fg=t.MUTED, font=t.UI_FONT, width=9, anchor="w").grid(
                row=r, column=0, sticky="w", pady=2)
            e = tk.Entry(left, textvariable=var, state="readonly", readonlybackground=t.FIELD, fg=t.FG,
                         relief="flat", font=font, highlightthickness=0)
            e.grid(row=r, column=1, sticky="ew", pady=2, ipady=3)
            copy = (lambda v=var, l=copy_label: app.copy_text(v.get(), l, self.name_var.get()))
            e.bind("<Double-1>", lambda ev, c=copy: c())
            t.button(left, "Copy", copy, primary=primary, small=True, width=6).grid(
                row=r, column=2, padx=(8, 0), pady=2)
        left.grid_columnconfigure(1, weight=1)

        right = tk.Frame(self, bg=t.PANEL)
        right.pack(side="left", fill="y", padx=(12, 16), pady=8)
        tk.Label(right, text="Info", bg=t.PANEL, fg=t.FG, font=t.UI_BOLD, anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.info_vars = {}
        for r, (key, text) in enumerate((("desc", "Description"), ("created", "Created"),
                                         ("changed", "Modified"), ("protected", "Protected"),
                                         ("users", "Users"), ("computers", "Computers")), start=1):
            tk.Label(right, text=text, bg=t.PANEL, fg=t.MUTED, font=t.UI_FONT, anchor="w", width=11).grid(
                row=r, column=0, sticky="w", pady=2)
            v = tk.StringVar()
            tk.Label(right, textvariable=v, bg=t.PANEL, fg=t.FG, font=t.DATA_FONT, anchor="w",
                     width=34, wraplength=300, justify="left").grid(row=r, column=1, sticky="w", pady=2)
            self.info_vars[key] = v

    def clear(self):
        for v in self.fmt_vars + [self.name_var, self.dn_var] + list(self.info_vars.values()):
            v.set("")
        self.title_lbl.configure(text="Selected OU")

    def show(self, guid, row, selected_count=1, counts_state="none"):
        if not guid:
            self.clear()
            return
        self.title_lbl.configure(text="Selected OU" + (f"  ·  {selected_count} selected" if selected_count > 1 else ""))
        for i, v in enumerate(self.fmt_vars):
            v.set(fmt_guid(guid, i))
        self.name_var.set(row["name"])
        self.dn_var.set(row["dn"])
        self.info_vars["desc"].set(row["desc"] or "—")
        self.info_vars["created"].set(row["created"] or "—")
        self.info_vars["changed"].set(row["changed"] or "—")
        self.info_vars["protected"].set("Yes" if row["protected"] else "No")
        for k in ("users", "computers"):
            if row.get(k) is not None:
                self.info_vars[k].set(f"{row[k]}   ({row[k + '_direct']} directly in this OU)")
            else:
                self.info_vars[k].set({"loading": "counting…", "error": "failed"}.get(counts_state, "—"))
