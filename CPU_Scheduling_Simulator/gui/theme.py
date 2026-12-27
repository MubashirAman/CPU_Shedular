"""Shared colours, fonts and small custom widgets for the CPU Scheduling Simulator GUI."""
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

C = {
    "bg": "#f1f5f9", "card": "#ffffff", "border": "#e2e8f0",
    "text": "#0f172a", "muted": "#64748b", "header": "#f8fafc",
    "sidebar": "#0f172a", "sidebar_hover": "#1e293b",
    "sidebar_active": "#2563eb", "sidebar_text": "#cbd5e1",
    "primary": "#2563eb", "primary_hover": "#1d4ed8",
    "danger": "#dc2626", "danger_hover": "#b91c1c",
    "success": "#16a34a", "success_hover": "#15803d",
    "secondary": "#e2e8f0", "secondary_hover": "#cbd5e1",
    "idle": "#cbd5e1",
}

ALGO_COLORS = {
    "FCFS": "#3b82f6",
    "SJF": "#10b981",
    "Round Robin": "#f59e0b",
    "Priority": "#8b5cf6",
}

PROCESS_COLORS = [
    "#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4",
    "#ec4899", "#84cc16", "#f97316", "#14b8a6", "#6366f1", "#a16207",
]

_family = "TkDefaultFont"
_mono = "TkFixedFont"


def font(size=10, bold=False, mono=False):
    return (_mono if mono else _family, size, "bold" if bold else "normal")


def init_theme(root):
    """Pick fonts and configure ttk styles. Call once after creating the root window."""
    global _family, _mono
    families = set(tkfont.families(root))
    for cand in ("Inter", "Segoe UI", "Noto Sans", "Ubuntu", "Cantarell", "DejaVu Sans", "Liberation Sans"):
        if cand in families:
            _family = cand
            break
    else:
        _family = tkfont.nametofont("TkDefaultFont").actual("family")
    for cand in ("DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono"):
        if cand in families:
            _mono = cand
            break
    else:
        _mono = tkfont.nametofont("TkFixedFont").actual("family")

    root.configure(bg=C["bg"])
    style = ttk.Style(root)
    style.theme_use("clam")
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Treeview", background=C["card"], fieldbackground=C["card"],
                    foreground=C["text"], rowheight=28, borderwidth=0, font=(_family, 10))
    style.configure("Treeview.Heading", background=C["header"], foreground=C["muted"],
                    font=(_family, 9, "bold"), relief="flat", padding=(2, 6), borderwidth=0)
    style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", C["text"])])
    style.map("Treeview.Heading", background=[("active", "#e2e8f0")])
    style.configure("TEntry", fieldbackground="#ffffff", foreground=C["text"],
                    bordercolor=C["border"], lightcolor=C["border"], darkcolor=C["border"],
                    padding=5, insertcolor=C["text"])
    style.map("TEntry", bordercolor=[("focus", C["primary"])],
              lightcolor=[("focus", C["primary"])], darkcolor=[("focus", C["primary"])],
              fieldbackground=[("disabled", "#f1f5f9")], foreground=[("disabled", "#94a3b8")])
    style.configure("TScrollbar", background="#cbd5e1", troughcolor=C["bg"],
                    bordercolor=C["bg"], arrowcolor=C["muted"], relief="flat")
    style.map("TScrollbar", background=[("active", "#94a3b8")])


_KINDS = {
    "primary":       ("primary", "primary_hover", "#ffffff"),
    "secondary":     ("secondary", "secondary_hover", "text"),
    "danger":        ("danger", "danger_hover", "#ffffff"),
    "success":       ("success", "success_hover", "#ffffff"),
    "nav":           ("sidebar", "sidebar_hover", "sidebar_text"),
    "nav_active":    ("sidebar_active", "sidebar_active", "#ffffff"),
    "choice":        ("secondary", "secondary_hover", "text"),
    "choice_active": ("primary", "primary_hover", "#ffffff"),
}


class FlatButton(tk.Label):
    """A flat, hoverable button (tk.Label based so colours work on every platform)."""

    def __init__(self, master, text, command=None, kind="primary", **kw):
        self.command = command
        self._enabled = True
        self._colors(kind)
        opts = dict(text=text, font=font(10, True), padx=14, pady=7, cursor="hand2", bd=0)
        opts.update(kw)
        super().__init__(master, bg=self._bg, fg=self._fg, **opts)
        self.bind("<Enter>", lambda e: self._enabled and self.configure(bg=self._hover))
        self.bind("<Leave>", lambda e: self.configure(bg=self._bg))
        self.bind("<ButtonRelease-1>", self._release)

    def _colors(self, kind):
        bg, hover, fg = _KINDS[kind]
        self._bg, self._hover, self._fg = C.get(bg, bg), C.get(hover, hover), C.get(fg, fg)

    def set_kind(self, kind):
        self._colors(kind)
        self.configure(bg=self._bg, fg=self._fg if self._enabled else C["muted"])

    def set_enabled(self, enabled):
        self._enabled = enabled
        self.configure(fg=self._fg if enabled else C["muted"], cursor="hand2" if enabled else "arrow")

    def _release(self, event):
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        if self._enabled and inside and self.command:
            self.command()


class Card(tk.Frame):
    """White rounded-look container with optional title. Put children in `card.body`."""

    def __init__(self, master, title=None, **kw):
        super().__init__(master, bg=C["card"], highlightbackground=C["border"],
                         highlightcolor=C["border"], highlightthickness=1, bd=0, **kw)
        if title:
            tk.Label(self, text=title, bg=C["card"], fg=C["text"], font=font(11, True),
                     anchor="w").pack(fill="x", padx=14, pady=(12, 6))
        self.body = tk.Frame(self, bg=C["card"])
        self.body.pack(fill="both", expand=True, padx=14, pady=(0, 12) if title else 12)


class MetricCard(tk.Frame):
    """Small KPI tile: coloured top bar, big value, caption."""

    def __init__(self, master, caption, accent):
        super().__init__(master, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        tk.Frame(self, bg=accent, height=3).pack(fill="x")
        self.value = tk.Label(self, text="-", font=font(14, True), bg=C["card"], fg=C["text"])
        self.value.pack(padx=4, pady=(6, 0))
        tk.Label(self, text=caption, font=font(8), bg=C["card"], fg=C["muted"]).pack(padx=2, pady=(0, 6))

    def set(self, text):
        self.value.configure(text=text)


def make_table(parent, columns, height=8, scrollbar=True):
    """Create a styled Treeview with a vertical scrollbar.

    columns: list of (key, heading, width). Returns (frame, tree).
    """
    frame = tk.Frame(parent, bg=C["card"])
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                        height=height, selectmode="browse")
    for key, heading, width in columns:
        tree.heading(key, text=heading)
        tree.column(key, width=width, minwidth=50, anchor="center")
    tree.pack(side="left", fill="both", expand=True)
    if scrollbar:
        bar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
    tree.tag_configure("odd", background="#f8fafc")
    return frame, tree
