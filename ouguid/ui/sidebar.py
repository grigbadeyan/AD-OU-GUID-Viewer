"""Left sidebar: quick jump to sub-OU, favorites and copy history."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..config import FORMAT_SHORT
from ..core.guid import fmt_guid
from . import theme as t


class Sidebar(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=t.PANEL, width=270)
        self.app = app
        self.sub_ous = {}       # name -> guid
        self.sub_names = []

        t.label(self, "Quick jump to sub-OU", bg=t.PANEL, font=t.UI_BOLD).pack(anchor="w", padx=10, pady=(10, 4))
        self.qj_var = tk.StringVar()
        self.qj = ttk.Combobox(self, textvariable=self.qj_var, font=t.DATA_FONT)
        self.qj.pack(fill="x", padx=10)
        self.qj.bind("<KeyRelease>", self._qj_filter)
        self.qj.bind("<Return>", lambda e: self._qj_go())
        self.qj.bind("<<ComboboxSelected>>", lambda e: self._qj_go())

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=(12, 6))

        fav = tk.Frame(nb, bg=t.PANEL)
        self.fav_lb = self._listbox(fav, t.DATA_FONT)
        self.fav_lb.bind("<<ListboxSelect>>", lambda e: self._fav_select())
        self.fav_lb.bind("<Double-1>", lambda e: self._fav_copy())
        fb = tk.Frame(fav, bg=t.PANEL)
        fb.pack(fill="x", padx=4, pady=(0, 6))
        t.button(fb, "Copy GUID", self._fav_copy, small=True).pack(side="left")
        t.button(fb, "Remove", self._fav_remove, primary=False, small=True).pack(side="left", padx=6)
        nb.add(fav, text="★ Favorites")

        hist = tk.Frame(nb, bg=t.PANEL)
        self.hist_lb = self._listbox(hist, t.UI_SMALL)
        self.hist_lb.bind("<<ListboxSelect>>", lambda e: self._hist_select())
        self.hist_lb.bind("<Double-1>", lambda e: self._hist_copy())
        hb = tk.Frame(hist, bg=t.PANEL)
        hb.pack(fill="x", padx=4, pady=(0, 6))
        t.button(hb, "Copy again", self._hist_copy, small=True).pack(side="left")
        t.button(hb, "Clear", self._hist_clear, primary=False, small=True).pack(side="left", padx=6)
        nb.add(hist, text="🕘 History")

    @staticmethod
    def _listbox(parent, font):
        lb = tk.Listbox(parent, bg=t.PANEL, fg=t.FG, selectbackground=t.ACCENT, highlightthickness=0,
                        bd=0, font=font, activestyle="none", exportselection=False)
        lb.pack(fill="both", expand=True, padx=4, pady=4)
        return lb

    # ---------------- quick jump ----------------
    def set_sub_ous(self, mapping):
        self.sub_ous = mapping
        self.sub_names = sorted(mapping, key=str.lower)
        self.qj.configure(values=self.sub_names)

    def _qj_filter(self, e):
        if e.keysym in ("Return", "Up", "Down", "Escape", "Tab"):
            return
        text = self.qj_var.get().strip().lower()
        self.qj.configure(values=[n for n in self.sub_names if text in n.lower()] if text else self.sub_names)

    def _qj_go(self):
        text = self.qj_var.get().strip().lower()
        if not text:
            return
        hits = ([n for n in self.sub_names if n.lower() == text]
                or [n for n in self.sub_names if text in n.lower()])
        if hits:
            self.app.reveal(self.sub_ous[hits[0]])
            self.qj_var.set(hits[0])
        else:
            self.app.show_toast("No OU matches", t.BAD)

    # ---------------- favorites ----------------
    def refresh_favorites(self):
        favs = self.app.settings["favorites"]
        rows = self.app.rows
        self.fav_lb.delete(0, "end")
        for i, f in enumerate(favs):
            r = rows.get(f["g"])
            if r:
                f["n"] = r["name"]
            self.fav_lb.insert("end", "★ " + f["n"] + ("" if r else "   (not in current base)"))
            self.fav_lb.itemconfig(i, fg=t.GOLD if r else t.MUTED)

    def _fav_item(self):
        s = self.fav_lb.curselection()
        favs = self.app.settings["favorites"]
        return favs[s[0]] if s and s[0] < len(favs) else None

    def _fav_select(self):
        f = self._fav_item()
        if f and not self.app.reveal(f["g"]):
            self.app.status.set(f"“{f['n']}” is not under the current search base")

    def _fav_copy(self):
        f = self._fav_item()
        if f:
            fi = self.app.fmt_index()
            self.app.copy_text(fmt_guid(f["g"], fi), f"GUID ({FORMAT_SHORT[fi]})", f["n"])

    def _fav_remove(self):
        f = self._fav_item()
        if f:
            self.app.settings.remove_favorite(f["g"])
            self.app.settings.save()
            self.app.refresh()
            self.refresh_favorites()

    # ---------------- history ----------------
    def refresh_history(self):
        self.hist_lb.delete(0, "end")
        for x in self.app.settings["history"]:
            self.hist_lb.insert("end", f"{x['t']}  {x['l']}  ·  {x.get('c') or ''}")

    def _hist_item(self):
        s = self.hist_lb.curselection()
        h = self.app.settings["history"]
        return h[s[0]] if s and s[0] < len(h) else None

    def _hist_select(self):
        x = self._hist_item()
        if x:
            self.app.status.set(f"History: {x['v'][:120]}")

    def _hist_copy(self):
        x = self._hist_item()
        if x:
            self.app.copy_text(x["v"], x["l"], x.get("c", ""))

    def _hist_clear(self):
        if self.app.settings["history"] and messagebox.askyesno("Clear history", "Clear copy history?"):
            self.app.settings.clear_history()
            self.app.settings.save()
            self.refresh_history()
