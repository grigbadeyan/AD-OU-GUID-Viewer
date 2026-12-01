"""Main window: toolbars, OU tree, sidebar, details panel, status bar."""
import tkinter as tk
from tkinter import ttk, messagebox

import os

from ..config import APP_NAME, AUTO_SERVER, FORMATS, FORMAT_SHORT, JOINS, ICON_ICO, ICON_PNG
from ..core import models
from ..core.dn import parent_dn, depth, split_dn
from ..core.guid import fmt_guid, parse_guids, DECIMAL
from ..services.ad_service import ADService
from ..services.settings_service import SettingsStore
from . import theme as t
from .base_picker import BasePickerDialog
from .check_dialog import CheckDialog
from .details_panel import DetailsPanel
from .export_dialog import ExportDialog
from .sidebar import Sidebar
from .task_runner import TaskRunner

TREE_COLUMNS = ("guid", "users", "computers", "dn")
# identify_column() ids -> what a double-click copies
COLUMN_COPY = {"#0": "name", "#1": "guid", "#2": "guid", "#3": "guid", "#4": "dn"}


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = SettingsStore()
        self.ad = ADService()
        self.tasks = TaskRunner(self, self._on_busy)

        self.rows = {}            # guid -> row (see core.models)
        self.dn_index = {}        # lower dn -> guid
        self.loaded_base = ""
        self.counts_state = "none"   # none / loading / done / error
        self._load_seq = 0
        self._toast_job = None
        self._pending_reveal = None
        self._dcs_loaded = False

        self.title(APP_NAME)
        self.geometry(self.settings["geometry"])
        self.minsize(1000, 600)
        self.configure(bg=t.BG)
        self._set_icon()
        self.style = t.apply_style(self)

        self._build_header()
        self._build_toolbars()
        self._build_body()
        self.details = DetailsPanel(self, self)
        self.details.pack(fill="x", padx=16, pady=(10, 4))
        self._build_statusbar()
        self.toast = tk.Label(self, bg=t.OK, fg="white", font=t.UI_BOLD, padx=16, pady=8)
        self._bind_keys()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.sidebar.refresh_history()
        self.sidebar.refresh_favorites()
        self.status.set("Press Load (F5) to load OUs")

    def _set_icon(self):
        try:
            if os.name == "nt" and os.path.exists(ICON_ICO):
                self.iconbitmap(default=ICON_ICO)   # also used by dialogs
            elif os.path.exists(ICON_PNG):
                self._icon_img = tk.PhotoImage(file=ICON_PNG)
                self.iconphoto(True, self._icon_img)
        except tk.TclError:
            pass

    # ================= layout =================
    def _build_header(self):
        h = tk.Frame(self, bg=t.BG)
        h.pack(fill="x", padx=16, pady=(12, 2))
        t.label(h, APP_NAME, muted=False, font=t.TITLE_FONT).pack(side="left")
        t.label(h, "Double-click any value to copy it").pack(side="left", padx=14, pady=(4, 0))

    def _build_toolbars(self):
        r1 = tk.Frame(self, bg=t.BG)
        r1.pack(fill="x", padx=16, pady=(8, 4))
        t.label(r1, "Server").pack(side="left")
        self.server_var = tk.StringVar(value=self.settings["server"])
        self.server_cb = ttk.Combobox(r1, textvariable=self.server_var, values=[AUTO_SERVER],
                                      width=26, font=t.UI_FONT, postcommand=self.load_dcs)
        self.server_cb.pack(side="left", padx=(8, 16))

        t.label(r1, "Search base").pack(side="left")
        self.base_var = tk.StringVar(value=self.settings["base"])
        self.base_entry = t.entry(r1, self.base_var, width=50)
        self.base_entry.pack(side="left", padx=(8, 4), ipady=5)
        t.button(r1, "…", self.open_base_picker, primary=False).pack(side="left", padx=(0, 6))
        self.load_btn = t.button(r1, "⟳  Load", self.load)
        self.load_btn.pack(side="left")

        self.auto_counts_var = tk.BooleanVar(value=self.settings["auto_counts"])
        ttk.Checkbutton(r1, text="Load user/computer counts", variable=self.auto_counts_var,
                        command=self._on_auto_counts).pack(side="left", padx=14)

        r2 = tk.Frame(self, bg=t.BG)
        r2.pack(fill="x", padx=16, pady=(4, 8))
        t.label(r2, "Find GUID").pack(side="left")
        self.find_var = tk.StringVar()
        self.find_entry = t.entry(r2, self.find_var, font=t.MONO, width=34)
        self.find_entry.pack(side="left", padx=(8, 4), ipady=5)
        t.button(r2, "Find", self.find_guid).pack(side="left", padx=(0, 16))

        t.label(r2, "Format").pack(side="left")
        self.format_cb = ttk.Combobox(r2, values=FORMATS, state="readonly", width=16, font=t.UI_FONT)
        fmt = self.settings["format"]
        self.format_cb.current(fmt if 0 <= fmt < len(FORMATS) else 0)
        self.format_cb.bind("<<ComboboxSelected>>", lambda e: self._on_format())
        self.format_cb.pack(side="left", padx=(8, 16))

        t.label(r2, "Multi-copy").pack(side="left")
        self.join_cb = ttk.Combobox(r2, values=list(JOINS), state="readonly", width=13, font=t.UI_FONT)
        self.join_cb.set(self.settings["join"] if self.settings["join"] in JOINS else "One per line")
        self.join_cb.pack(side="left", padx=(8, 16))

        t.button(r2, "✓  Check list…", self.open_check, primary=False).pack(side="left")
        t.button(r2, "⬇  Export…", self.open_export, primary=False).pack(side="left", padx=6)

        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *_: self.refresh())
        clear = t.button(r2, "✕", lambda: self.filter_var.set(""), primary=False)
        clear.configure(padx=8)
        clear.pack(side="right")
        self.filter_entry = t.entry(r2, self.filter_var, width=24)
        self.filter_entry.pack(side="right", padx=(8, 4), ipady=5)
        t.label(r2, "🔍 Filter").pack(side="right")

    def _build_body(self):
        pw = ttk.PanedWindow(self, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=16)
        self.sidebar = Sidebar(pw, self)
        pw.add(self.sidebar, weight=0)

        wrap = tk.Frame(pw, bg=t.PANEL)
        self.tree = ttk.Treeview(wrap, columns=TREE_COLUMNS, show="tree headings", selectmode="extended")
        widths = self.settings.get("columns") or {}
        for col, text, w, anchor in (("#0", "OU Name", 250, "w"), ("guid", "GUID", 390, "w"),
                                     ("users", "Users", 70, "center"), ("computers", "Computers", 90, "center"),
                                     ("dn", "Distinguished Name", 400, "w")):
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=int(widths.get(col, w)), anchor=anchor, minwidth=50)
        self.tree.tag_configure("fav", foreground=t.GOLD)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        pw.add(wrap, weight=1)
        self._update_heading()

        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-3>", self.popup)

        self.menu = t.menu(self)
        self.menu.add_command(label="Copy GUID                 Ctrl+C", command=lambda: self.copy_selected("guid"))
        as_menu = t.menu(self.menu)
        for i, f in enumerate(FORMATS):
            as_menu.add_command(label=f, command=lambda i=i: self.copy_selected("guid", i))
        self.menu.add_cascade(label="Copy GUID as", menu=as_menu)
        self.menu.add_command(label="Copy Name", command=lambda: self.copy_selected("name"))
        self.menu.add_command(label="Copy DN", command=lambda: self.copy_selected("dn"))
        self.menu.add_command(label="Copy Name + GUID", command=lambda: self.copy_selected("name_guid"))
        self.menu.add_separator()
        self.menu.add_command(label="Add / remove favorite   Ctrl+D", command=self.toggle_favorite)
        self.menu.add_command(label="Use as search base", command=self.use_as_base)
        self.menu.add_command(label="Export selected…", command=lambda: self.open_export("selected"))
        self.menu.add_separator()
        self.menu.add_command(label="Expand all", command=lambda: self.set_open(True))
        self.menu.add_command(label="Collapse all", command=lambda: self.set_open(False))

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=t.BG)
        bar.pack(fill="x", padx=16, pady=(2, 8))
        self.status = tk.StringVar()
        tk.Label(bar, textvariable=self.status, bg=t.BG, fg=t.MUTED, font=t.UI_FONT, anchor="w").pack(side="left")
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=120)
        tk.Label(bar, text="Ctrl+C copy · Ctrl+G find · Ctrl+F filter · Ctrl+D favorite · Ctrl+L check · Ctrl+E export · F5 load",
                 bg=t.BG, fg=t.MUTED, font=t.UI_SMALL).pack(side="right")

    def _bind_keys(self):
        self.base_entry.bind("<Return>", lambda e: self.load())
        self.server_cb.bind("<Return>", lambda e: self.load())
        self.find_entry.bind("<Return>", lambda e: self.find_guid())
        self.bind("<Control-c>", self._ctrl_c)
        self.bind("<Control-f>", lambda e: self._focus(self.filter_entry))
        self.bind("<Control-g>", lambda e: self._focus(self.find_entry))
        self.bind("<Control-d>", lambda e: self.toggle_favorite())
        self.bind("<Control-l>", lambda e: self.open_check())
        self.bind("<Control-b>", lambda e: self.open_base_picker())
        self.bind("<Control-e>", lambda e: self.open_export())
        self.bind("<Escape>", lambda e: self.filter_var.set(""))
        self.bind("<F5>", lambda e: self.load())

    def _focus(self, widget):
        widget.focus_set()
        widget.select_range(0, "end")

    # ================= state helpers =================
    def server(self):
        s = self.server_var.get().strip()
        return "" if not s or s == AUTO_SERVER else s

    def fmt_index(self):
        i = self.format_cb.current()
        return i if i >= 0 else DECIMAL

    def _on_busy(self, busy):
        if busy:
            self.progress.pack(side="left", padx=12)
            self.progress.start(12)
            self.config(cursor="watch")
        else:
            self.progress.stop()
            self.progress.pack_forget()
            self.config(cursor="")

    # ================= loading =================
    def load(self):
        base = self.base_var.get().strip()
        if not base:
            self._detect_base_then_load()
            return
        self._load_seq += 1
        seq = self._load_seq
        self.load_btn.configure(state="disabled", text="Loading…")
        self.status.set(f"Loading OUs under {base} …")

        def done(ok, data):
            self.load_btn.configure(state="normal", text="⟳  Load")
            if seq != self._load_seq:
                return
            if not ok:
                self.status.set("Error while loading")
                messagebox.showerror("Load failed", str(data))
                return
            same = self.loaded_base.lower() == base.lower()
            self.set_rows(models.build_rows(data, self.rows if same else None), base)
            self.status.set(f"{len(self.rows)} OU(s) loaded from {base}")
            self.settings["base"] = base
            self.settings["server"] = self.server_var.get()
            if self._pending_reveal in self.rows:
                self.reveal(self._pending_reveal)
            self._pending_reveal = None
            if self.auto_counts_var.get():
                self.load_counts(seq)

        self.tasks.run(self.ad.get_ous, done, base, self.server())

    def _detect_base_then_load(self):
        self.status.set("Detecting current domain…")

        def done(ok, data):
            if not ok or not data or not data.get("Root"):
                self.status.set("Could not detect domain — enter a search base")
                messagebox.showerror("Domain not detected",
                                     f"Could not detect the current domain.\n\n{data}\n\n"
                                     "Enter a search base manually or choose one with the … button.")
                return
            self.base_var.set(data["Root"])
            self.load()

        self.tasks.run(self.ad.get_domain, done, self.server())

    def load_counts(self, seq):
        base = self.loaded_base
        self.counts_state = "loading"
        self.on_select()

        def done(ok, data):
            if seq != self._load_seq:
                return
            if not ok:
                self.counts_state = "error"
                self.status.set(f"Counts failed: {data}")
                self.on_select()
                return
            models.apply_counts(self.rows, self.dn_index, base, data)
            self.counts_state = "done"
            for g, r in self.rows.items():
                if self.tree.exists(g):
                    self.tree.set(g, "users", r["users"])
                    self.tree.set(g, "computers", r["computers"])
            self.on_select()
            self.status.set(f"{len(self.rows)} OU(s) loaded · {len(data or [])} users/computers counted")

        self.tasks.run(self.ad.get_user_computer_dns, done, base, self.server())

    def _on_auto_counts(self):
        self.settings["auto_counts"] = self.auto_counts_var.get()
        if self.auto_counts_var.get() and self.rows and self.counts_state != "done":
            self.load_counts(self._load_seq)

    def load_dcs(self):
        if self._dcs_loaded:
            return
        self._dcs_loaded = True
        self.status.set("Loading domain controller list…")

        def done(ok, data):
            if ok and data:
                self.server_cb.configure(values=[AUTO_SERVER] + list(data))
                self.status.set(f"{len(data)} domain controller(s) found — open the list again to choose")
            else:
                self._dcs_loaded = False
                self.status.set("Could not load domain controller list")

        self.tasks.run(self.ad.get_domain_controllers, done)

    def set_rows(self, rows, base):
        self.rows = rows
        self.loaded_base = base
        self.dn_index = models.dn_index(rows)
        self.counts_state = "done" if any(r.get("users") is not None for r in rows.values()) else "none"
        self.sidebar.set_sub_ous(models.direct_children(rows, base))
        self.refresh()
        self.sidebar.refresh_favorites()

    # ================= tree =================
    def _update_heading(self):
        self.tree.heading("guid", text=f"GUID  ({FORMAT_SHORT[self.fmt_index()]})")

    def _on_format(self):
        self.settings["format"] = self.fmt_index()
        self._update_heading()
        self.refresh()

    def refresh(self):
        text = self.filter_var.get().strip().lower()
        sel = self.tree.selection()
        keep = sel[0] if sel else None
        self.tree.delete(*self.tree.get_children())
        fi = self.fmt_index()
        favs = self.settings.favorite_guids()

        def insert(parent, g, r):
            cnt = lambda k: "" if r.get(k) is None else r[k]
            self.tree.insert(parent, "end", iid=g, open=True,
                             text=("★ " if g in favs else "") + r["name"],
                             values=(fmt_guid(g, fi), cnt("users"), cnt("computers"), r["dn"]),
                             tags=("fav",) if g in favs else ())

        if text:
            n = 0
            for g, r in sorted(self.rows.items(), key=lambda x: x[1]["name"].lower()):
                if models.matches(g, r, text, fmt_guid(g, DECIMAL)):
                    insert("", g, r)
                    n += 1
            self.status.set(f"{n} of {len(self.rows)} OU(s) match “{self.filter_var.get().strip()}”")
        else:
            for g, r in sorted(self.rows.items(), key=lambda x: (depth(x[1]["dn"]), x[1]["name"].lower())):
                pg = self.dn_index.get(parent_dn(r["dn"]).lower())
                insert(pg if pg and self.tree.exists(pg) else "", g, r)

        if keep and self.tree.exists(keep):
            self.tree.selection_set(keep)
            self.tree.focus(keep)
            self.tree.see(keep)
        else:
            kids = self.tree.get_children()
            if kids:
                self.tree.selection_set(kids[0])
                self.tree.focus(kids[0])
            else:
                self.on_select()

    def set_open(self, state):
        def walk(item):
            for c in self.tree.get_children(item):
                self.tree.item(c, open=state)
                walk(c)
        walk("")

    def reveal(self, g):
        """Select and scroll to an OU. Returns False if it is not loaded."""
        if g not in self.rows:
            return False
        if self.filter_var.get():
            self.filter_var.set("")
        if self.tree.exists(g):
            self.tree.see(g)
            self.tree.selection_set(g)
            self.tree.focus(g)
            self.flash()
        return True

    def all_items(self):
        """All loaded OUs in tree order (parents before children, alphabetical)."""
        key = lambda x: [p.lower() for p in reversed(split_dn(x[1]["dn"]))]
        return sorted(self.rows.items(), key=key)

    def visible_items(self):
        """OUs currently in the list (respects the filter), in display order."""
        out = []

        def walk(parent):
            for iid in self.tree.get_children(parent):
                if iid in self.rows:
                    out.append((iid, self.rows[iid]))
                walk(iid)
        walk("")
        return out

    def selected_guids(self):
        return [g for g in self.tree.selection() if g in self.rows]

    def on_select(self, _=None):
        sel = self.selected_guids()
        if sel:
            self.details.show(sel[0], self.rows[sel[0]], len(sel), self.counts_state)
        else:
            self.details.clear()

    def on_double_click(self, e):
        iid = self.tree.identify_row(e.y)
        if not iid or iid not in self.rows:
            return
        col = self.tree.identify_column(e.x)
        if col == "#0" and "indicator" in self.tree.identify_element(e.x, e.y):
            return  # expand/collapse arrow
        r = self.rows[iid]
        what = COLUMN_COPY.get(col, "guid")
        if what == "name":
            self.copy_text(r["name"], "Name", r["name"])
        elif what == "dn":
            self.copy_text(r["dn"], "DN", r["name"])
        else:
            fi = self.fmt_index()
            self.copy_text(fmt_guid(iid, fi), f"GUID ({FORMAT_SHORT[fi]})", r["name"])
        self.flash()
        return "break"

    def popup(self, e):
        iid = self.tree.identify_row(e.y)
        if iid:
            if iid not in self.tree.selection():
                self.tree.selection_set(iid)
            self.menu.tk_popup(e.x_root, e.y_root)

    # ================= copy =================
    def copy_selected(self, kind, fi=None):
        sel = self.selected_guids()
        if not sel:
            return
        fi = self.fmt_index() if fi is None else fi
        parts = []
        for g in sel:
            r = self.rows[g]
            parts.append({"guid": fmt_guid(g, fi), "name": r["name"], "dn": r["dn"],
                          "name_guid": f"{r['name']}\t{fmt_guid(g, fi)}"}[kind])
        text = (JOINS.get(self.join_cb.get(), "\n") if len(parts) > 1 else "").join(parts)
        label = {"guid": f"GUID ({FORMAT_SHORT[fi]})", "name": "Name", "dn": "DN",
                 "name_guid": "Name + GUID"}[kind]
        ctx = self.rows[sel[0]]["name"] if len(sel) == 1 else f"{len(sel)} OUs"
        self.copy_text(text, label if len(sel) == 1 else f"{len(sel)} × {label}", ctx)
        self.flash()

    def _ctrl_c(self, e):
        if isinstance(self.focus_get(), (tk.Entry, ttk.Entry, tk.Text)):
            return  # let text fields copy their own selection
        self.copy_selected("guid")

    def copy_text(self, text, label, ctx=""):
        if not text:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        short = text.replace("\n", " ⏎ ")
        self.status.set(f"Copied {label}: {short if len(short) < 100 else short[:100] + '…'}")
        self.show_toast(f"✓  {label} copied")
        self.settings.add_history(label, ctx, text)
        self.sidebar.refresh_history()

    def flash(self):
        t.set_selection_color(self.style, t.OK)
        self.after(450, lambda: t.set_selection_color(self.style, t.ACCENT))

    def show_toast(self, msg, color=t.OK):
        self.toast.configure(text=msg, bg=color)
        self.toast.place(relx=0.5, rely=0.05, anchor="n")
        self.toast.lift()
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(1500, self.toast.place_forget)

    # ================= favorites / base =================
    def toggle_favorite(self):
        sel = self.selected_guids()
        if not sel:
            return
        add = sel[0] not in self.settings.favorite_guids()
        for g in sel:
            if add:
                self.settings.add_favorite(g, self.rows[g]["name"])
            else:
                self.settings.remove_favorite(g)
        self.show_toast("★  Added to favorites" if add else "Removed from favorites", t.GOLD if add else t.FIELD)
        self.settings.save()
        self.refresh()
        self.sidebar.refresh_favorites()

    def use_as_base(self):
        sel = self.selected_guids()
        if sel:
            self.base_var.set(self.rows[sel[0]]["dn"])
            self.load()

    # ================= find GUID =================
    def find_guid(self):
        items = [c for _, c in parse_guids(self.find_var.get()) if c]
        if not items:
            self.show_toast("Not a recognized GUID", t.BAD)
            return
        cands = items[0]
        for c in cands:
            if c in self.rows:
                self.reveal(c)
                self.status.set(f"Found: {self.rows[c]['dn']}")
                return
        self.status.set("Not under current search base — searching whole domain…")

        def done(ok, data):
            if not ok:
                messagebox.showerror("Lookup failed", str(data))
                return
            hit = next((d for d in data or [] if d.get("F")), None)
            if not hit:
                self.status.set("No object with this GUID exists in AD")
                messagebox.showinfo("Not found", "No object with this GUID exists in AD.")
                return
            self.status.set(f"Found outside current base: {hit['D']}")
            if hit["K"] == "organizationalUnit":
                if messagebox.askyesno(
                        "Found outside search base",
                        f"{hit['N']}\n{hit['D']}\n\nThis OU is outside the current search base.\n"
                        f"Load its parent as the search base and show it?"):
                    self.base_var.set(parent_dn(hit["D"]))
                    self._pending_reveal = hit["G"].lower()
                    self.load()
            else:
                messagebox.showinfo("Not an OU", f"This GUID belongs to a {hit['K']}, not an OU:\n\n"
                                                 f"{hit['N']}\n{hit['D']}")

        self.tasks.run(self.ad.lookup_guids, done, cands, self.server())

    # ================= dialogs =================
    def open_check(self):
        CheckDialog(self)

    def open_base_picker(self):
        BasePickerDialog(self)

    def open_export(self, scope=None):
        if not self.rows:
            self.show_toast("Load OUs first", t.BAD)
            return
        if scope is None:
            scope = "visible" if self.filter_var.get().strip() else "all"
        ExportDialog(self, scope)

    # ================= close =================
    def on_close(self):
        try:
            s = self.settings
            s["geometry"] = self.geometry()
            s["columns"] = {c: self.tree.column(c, "width") for c in ("#0",) + TREE_COLUMNS}
            s["format"] = self.fmt_index()
            s["join"] = self.join_cb.get()
            s["server"] = self.server_var.get()
            s["base"] = self.base_var.get().strip()
            s["auto_counts"] = self.auto_counts_var.get()
            s.save()
        finally:
            self.destroy()
