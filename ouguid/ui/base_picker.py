"""'Choose search base' dialog: browse the domain OU tree and pick one."""
import tkinter as tk
from tkinter import ttk, messagebox

from ..core.dn import parent_dn, depth
from . import theme as t


class BasePickerDialog:
    def __init__(self, app):
        self.app = app
        self.data = {"root": None, "dns": "", "ous": []}

        w = self.win = t.dialog(app, "Choose search base", "760x600")
        top = tk.Frame(w, bg=t.BG)
        top.pack(fill="x", padx=12, pady=10)
        t.label(top, "🔍 Filter").pack(side="left")
        self.fvar = tk.StringVar()
        fe = t.entry(top, self.fvar, width=40)
        fe.pack(side="left", padx=8, ipady=4)
        fe.focus_set()

        wrap = tk.Frame(w, bg=t.PANEL)
        wrap.pack(fill="both", expand=True, padx=12)
        self.tree = ttk.Treeview(wrap, columns=("dn",), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="OU", anchor="w")
        self.tree.heading("dn", text="Distinguished Name", anchor="w")
        self.tree.column("#0", width=280)
        self.tree.column("dn", width=440)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        bottom = tk.Frame(w, bg=t.BG)
        bottom.pack(fill="x", padx=12, pady=10)
        self.info = tk.StringVar(value="Loading OU tree…")
        tk.Label(bottom, textvariable=self.info, bg=t.BG, fg=t.MUTED, font=t.UI_FONT).pack(side="left")
        t.button(bottom, "Cancel", w.destroy, primary=False).pack(side="right")
        t.button(bottom, "Use as search base", self.choose).pack(side="right", padx=6)

        self.fvar.trace_add("write", lambda *_: self.fill())
        self.tree.bind("<Double-1>", self.choose)
        self.tree.bind("<Return>", self.choose)
        app.tasks.run(app.ad.get_ou_tree, self.loaded, app.server())

    def loaded(self, ok, d):
        if not self.win.winfo_exists():
            return
        if not ok:
            self.info.set("Failed to load")
            messagebox.showerror("Error", str(d), parent=self.win)
            return
        self.data = {"root": d["Root"], "dns": d["DNS"], "ous": d.get("OUs") or []}
        self.info.set(f"{len(self.data['ous'])} OUs in {self.data['dns']}")
        self.fill()

    def fill(self):
        tree, data = self.tree, self.data
        tree.delete(*tree.get_children())
        if not data["root"]:
            return
        f = self.fvar.get().strip().lower()
        if f:
            for o in sorted(data["ous"], key=lambda o: o["N"].lower()):
                if f in o["N"].lower() or f in o["D"].lower():
                    tree.insert("", "end", iid=o["D"].lower(), text=o["N"], values=(o["D"],))
            return
        tree.insert("", "end", iid=data["root"].lower(), text=data["dns"], values=(data["root"],), open=True)
        for o in sorted(data["ous"], key=lambda o: (depth(o["D"]), o["N"].lower())):
            p = parent_dn(o["D"]).lower()
            tree.insert(p if tree.exists(p) else "", "end", iid=o["D"].lower(), text=o["N"], values=(o["D"],))
        cur = self.app.base_var.get().strip().lower()
        if tree.exists(cur):
            tree.see(cur)
            tree.selection_set(cur)

    def choose(self, _=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.app.base_var.set(self.tree.set(sel[0], "dn"))
        self.win.destroy()
        self.app.load()
