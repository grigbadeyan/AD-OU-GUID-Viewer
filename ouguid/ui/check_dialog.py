"""'Check list' dialog: verify a pasted list of GUIDs against loaded OUs and the domain."""
import os
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ..core.guid import parse_guids
from ..services.export_service import export_table, FILE_TYPES
from . import theme as t
from .export_dialog import open_file


class CheckDialog:
    def __init__(self, app):
        self.app = app
        self.results = []      # (raw, status, name, dn, tag, guid_or_None)
        self.guid_of = {}

        w = self.win = t.dialog(app, "Check GUID list", "1100x650")
        t.label(w, "Paste GUIDs from a config (any format, one per line). Each is checked against the "
                   "loaded OUs, then against the whole domain.").pack(anchor="w", padx=14, pady=(12, 6))
        self.txt = tk.Text(w, height=8, bg=t.FIELD, fg=t.FG, insertbackground=t.FG, relief="flat",
                           font=t.MONO, wrap="none", highlightthickness=1,
                           highlightbackground=t.FIELD, highlightcolor=t.ACCENT)
        self.txt.pack(fill="x", padx=14)
        self.txt.focus_set()

        bar = tk.Frame(w, bg=t.BG)
        bar.pack(fill="x", padx=14, pady=8)
        self.summary = tk.StringVar()
        t.button(bar, "Check", self.check).pack(side="left")
        t.button(bar, "Copy missing", self.copy_missing, primary=False).pack(side="left", padx=6)
        t.button(bar, "Copy results", self.copy_results, primary=False).pack(side="left")
        t.button(bar, "⬇  Export…", self.export_results, primary=False).pack(side="left", padx=6)
        tk.Label(bar, textvariable=self.summary, bg=t.BG, fg=t.FG, font=t.UI_FONT).pack(side="left", padx=16)

        wrap = tk.Frame(w, bg=t.PANEL)
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        self.res = ttk.Treeview(wrap, columns=("input", "status", "name", "dn"), show="headings")
        for col, text, wd in (("input", "Input", 300), ("status", "Status", 200),
                              ("name", "Name", 180), ("dn", "DN", 380)):
            self.res.heading(col, text=text, anchor="w")
            self.res.column(col, width=wd, anchor="w")
        for tag, color in (("ok", t.OK), ("warn", t.WARN), ("bad", t.BAD), ("unk", t.MUTED)):
            self.res.tag_configure(tag, foreground=color)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.res.yview)
        self.res.configure(yscrollcommand=vsb.set)
        self.res.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.res.bind("<Double-1>", self.open_in_main)
        w.bind("<Control-Return>", lambda e: self.check())
        t.label(w, "Ctrl+Enter = Check · double-click a found OU to show it in the main window",
                font=t.UI_SMALL).pack(anchor="w", padx=14, pady=(0, 8))

    # ---------------------------------------------------------
    def show(self):
        self.res.delete(*self.res.get_children())
        self.guid_of.clear()
        counts = {"ok": 0, "warn": 0, "bad": 0, "unk": 0}
        for raw, status, name, dn, tag, g in self.results:
            iid = self.res.insert("", "end", values=(raw, status, name, dn), tags=(tag,))
            self.guid_of[iid] = g
            counts[tag] += 1
        self.summary.set(f"✔ {counts['ok']} found   ⚠ {counts['warn']} outside base / not OU   "
                         f"✖ {counts['bad']} missing   ? {counts['unk']} unrecognized")

    def check(self):
        items = parse_guids(self.txt.get("1.0", "end"))
        self.results = []
        if not items:
            self.show()
            self.summary.set("Nothing to check")
            return
        rows = self.app.rows
        tmp = [None] * len(items)
        unresolved = []
        for i, (raw, cands) in enumerate(items):
            if not cands:
                tmp[i] = (raw, "? Unrecognized", "", "", "unk", None)
                continue
            hit = next((c for c in cands if c in rows), None)
            if hit:
                tmp[i] = (raw, "✔ Found", rows[hit]["name"], rows[hit]["dn"], "ok", hit)
            else:
                unresolved.append(i)

        if not unresolved:
            self.results = tmp
            self.show()
            return

        guids = sorted({c for i in unresolved for c in items[i][1]})
        self.summary.set(f"Checking {len(unresolved)} item(s) in AD…")

        def done(ok, data):
            found = {d["G"].lower(): d for d in (data or []) if ok and d.get("F")}
            for i in unresolved:
                raw, cands = items[i]
                hit = next((found[c] for c in cands if c in found), None)
                if not ok:
                    tmp[i] = (raw, "! Lookup failed", "", "", "bad", None)
                elif hit is None:
                    tmp[i] = (raw, "✖ Missing in AD", "", "", "bad", None)
                elif hit["K"] == "organizationalUnit":
                    tmp[i] = (raw, "⚠ OU outside search base", hit["N"], hit["D"], "warn", None)
                else:
                    tmp[i] = (raw, f"⚠ Not an OU ({hit['K']})", hit["N"], hit["D"], "warn", None)
            if not self.win.winfo_exists():
                return
            self.results = tmp
            self.show()
            if not ok:
                messagebox.showerror("Lookup failed", str(data), parent=self.win)

        self.app.tasks.run(self.app.ad.lookup_guids, done, guids, self.app.server())

    def copy_missing(self):
        miss = [r[0] for r in self.results if r[4] == "bad"]
        if miss:
            self.app.copy_text("\n".join(miss), f"{len(miss)} missing GUID(s)", "Check list")
        else:
            self.app.show_toast("Nothing missing", t.FIELD)

    def copy_results(self):
        if self.results:
            lines = ["Input\tStatus\tName\tDN"] + ["\t".join(r[:4]) for r in self.results]
            self.app.copy_text("\n".join(lines), "Check results", "Check list")

    def export_results(self):
        if not self.results:
            self.app.show_toast("Run Check first", t.BAD)
            return
        path = filedialog.asksaveasfilename(
            parent=self.win, title="Export check results", defaultextension=".xlsx",
            initialfile=f"GUID_check_{time.strftime('%Y-%m-%d')}.xlsx",
            initialdir=self.app.settings.get("export_dir") or os.path.expanduser("~"), filetypes=FILE_TYPES)
        if not path:
            return
        try:
            path = export_table(path, ["Input", "Status", "Name", "DN"],
                                [list(r[:4]) for r in self.results], sheet_name="Check")
        except Exception as ex:
            messagebox.showerror("Export failed", str(ex), parent=self.win)
            return
        self.app.settings["export_dir"] = os.path.dirname(path)
        self.app.show_toast("⬇  Check results exported")
        open_file(path)

    def open_in_main(self, _=None):
        sel = self.res.selection()
        g = self.guid_of.get(sel[0]) if sel else None
        if g:
            self.app.reveal(g)
            self.app.lift()
