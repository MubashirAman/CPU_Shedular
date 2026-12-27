"""Process data model (with validation) and the Process Management panel."""
import re
import tkinter as tk
from dataclasses import dataclass, replace
from tkinter import messagebox, ttk

import theme
from theme import C, Card, FlatButton, make_table

MAX_PROCESSES = 100
MAX_VALUE = 10000
PID_RE = re.compile(r"[A-Za-z0-9_-]{1,16}")
INT_RE = re.compile(r"[+-]?[0-9]+")

SAMPLE_WORKLOAD = [
    ("P1", 0, 5, 2),
    ("P2", 1, 3, 4),
    ("P3", 2, 8, 1),
    ("P4", 3, 6, 3),
]


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int
    remaining: int = 0


def parse_int(text, label, minimum, rule):
    text = ("" if text is None else str(text)).strip()
    if not text:
        raise ValueError(f"{label} is required.")
    if not INT_RE.fullmatch(text):
        raise ValueError(f"{label} must be a whole number, not '{text}'.")
    value = int(text)
    if value < minimum:
        raise ValueError(rule)
    if value > MAX_VALUE:
        raise ValueError(f"{label} cannot be larger than {MAX_VALUE}.")
    return value


class ProcessManager:
    """Holds the process list, validates input and notifies listeners.

    Listeners are called with kind == "structure" (list changed) or
    "remaining" (only the Remaining Time column changed).
    """

    def __init__(self):
        self._items = []
        self._listeners = []

    def subscribe(self, callback):
        self._listeners.append(callback)

    def _emit(self, kind):
        for callback in list(self._listeners):
            callback(kind)

    def __len__(self):
        return len(self._items)

    def snapshot(self):
        return [replace(p) for p in self._items]

    def get(self, pid):
        for p in self._items:
            if p.pid == pid:
                return replace(p)
        return None

    def build(self, pid, arrival, burst, priority, editing=None):
        """Validate raw field text and return a Process (raises ValueError)."""
        pid = ("" if pid is None else str(pid)).strip()
        if not pid:
            raise ValueError("Process ID is required.")
        if not PID_RE.fullmatch(pid):
            raise ValueError("Process ID may contain only letters, digits, '_' and '-' (max 16 characters).")
        for other in self._items:
            if other.pid.lower() == pid.lower() and other.pid != editing:
                raise ValueError(f"Process ID '{other.pid}' already exists. IDs must be unique.")
        arrival_v = parse_int(arrival, "Arrival time", 0, "Arrival time cannot be negative.")
        burst_v = parse_int(burst, "Burst time", 1, "Burst time must be a positive whole number (at least 1).")
        priority_v = parse_int(priority, "Priority", 0, "Priority cannot be negative (0 is the highest priority).")
        return Process(pid, arrival_v, burst_v, priority_v, burst_v)

    def add(self, pid, arrival, burst, priority):
        if len(self._items) >= MAX_PROCESSES:
            raise ValueError(f"A maximum of {MAX_PROCESSES} processes is supported.")
        self._items.append(self.build(pid, arrival, burst, priority))
        self._emit("structure")

    def update(self, original_pid, pid, arrival, burst, priority):
        for i, existing in enumerate(self._items):
            if existing.pid == original_pid:
                self._items[i] = self.build(pid, arrival, burst, priority, editing=original_pid)
                self._emit("structure")
                return
        raise ValueError(f"Process '{original_pid}' no longer exists.")

    def remove(self, pid):
        before = len(self._items)
        self._items = [p for p in self._items if p.pid != pid]
        if len(self._items) == before:
            raise ValueError(f"Process '{pid}' no longer exists.")
        self._emit("structure")

    def clear(self):
        self._items = []
        self._emit("structure")

    def replace_all(self, rows):
        self._items = []
        for row in rows:
            self._items.append(self.build(*row))
        self._emit("structure")

    def set_remaining_zero(self):
        for p in self._items:
            p.remaining = 0
        self._emit("remaining")

    def reset_remaining(self):
        for p in self._items:
            p.remaining = p.burst
        self._emit("remaining")


class ProcessPanel(Card):
    """Form + table for adding, editing and removing processes."""

    HINT = "Select a row to edit it (then click Update) or to Remove it."
    FIELDS = (("pid", "Process ID"), ("arrival", "Arrival Time"),
              ("burst", "Burst Time"), ("priority", "Priority (0=top)"))

    def __init__(self, master, manager):
        super().__init__(master, title="Process Management")
        self.manager = manager
        self.selected = None
        body = self.body

        form = tk.Frame(body, bg=C["card"])
        form.pack(fill="x")
        self.vars = {key: tk.StringVar() for key, _ in self.FIELDS}
        for col, (key, text) in enumerate(self.FIELDS):
            form.grid_columnconfigure(col, weight=1, uniform="fields")
            pad = (0 if col == 0 else 6, 0)
            tk.Label(form, text=text, bg=C["card"], fg=C["muted"], font=theme.font(9),
                     anchor="w").grid(row=0, column=col, sticky="w", padx=pad)
            entry = ttk.Entry(form, textvariable=self.vars[key], width=8, justify="center")
            entry.grid(row=1, column=col, sticky="ew", padx=pad, pady=(2, 0))
            entry.bind("<Return>", lambda _e: self.on_add())
            if key == "pid":
                self.pid_entry = entry

        self.msg = tk.Label(body, text=self.HINT, bg=C["card"], fg=C["muted"], font=theme.font(9),
                            anchor="nw", justify="left", wraplength=385)
        self.msg.pack(fill="x", pady=(6, 6))

        buttons = tk.Frame(body, bg=C["card"])
        buttons.pack(fill="x", pady=(0, 8))
        for text, command, kind in (("Add", self.on_add, "primary"), ("Update", self.on_update, "secondary"),
                                    ("Remove", self.on_remove, "secondary"), ("Clear All", self.clear_all, "danger"),
                                    ("Sample", self.load_sample, "secondary")):
            FlatButton(buttons, text, command, kind, padx=11).pack(side="left", padx=(0, 6))

        frame, self.tree = make_table(body, [
            ("pid", "PID", 70), ("arrival", "Arrival", 70), ("burst", "Burst", 70),
            ("priority", "Priority", 70), ("remaining", "Remaining", 80)], height=5)
        frame.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        manager.subscribe(lambda kind: self.refresh())
        self.reset_form()
        self.refresh()

    # ---------------------------------------------------------------- helpers
    def _read(self):
        return tuple(self.vars[key].get() for key, _ in self.FIELDS)

    def _suggest_pid(self):
        used = {p.pid.lower() for p in self.manager.snapshot()}
        k = 1
        while f"p{k}" in used:
            k += 1
        return f"P{k}"

    def reset_form(self):
        self.vars["pid"].set(self._suggest_pid())
        self.vars["arrival"].set("0")
        self.vars["burst"].set("")
        self.vars["priority"].set("1")

    def _show(self, text, ok=False):
        self.msg.configure(text=text, fg=C["success"] if ok else C["danger"])

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, p in enumerate(self.manager.snapshot()):
            self.tree.insert("", "end", iid=p.pid, tags=("odd",) if i % 2 else (),
                             values=(p.pid, p.arrival, p.burst, p.priority, p.remaining))
        self.selected = None

    # --------------------------------------------------------------- actions
    def on_add(self):
        try:
            self.manager.add(*self._read())
        except ValueError as exc:
            self._show(str(exc))
            return
        self._show("Process added.", ok=True)
        self.reset_form()
        self.pid_entry.focus_set()

    def on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        p = self.manager.get(selection[0])
        if p is None:
            return
        self.selected = p.pid
        for key, value in (("pid", p.pid), ("arrival", p.arrival), ("burst", p.burst), ("priority", p.priority)):
            self.vars[key].set(str(value))
        self.msg.configure(text=f"Editing {p.pid}: change the values, then click Update Selected.",
                           fg=C["muted"])

    def on_update(self):
        if not self.selected:
            self._show("Select a process in the table first.")
            return
        original = self.selected
        try:
            self.manager.update(original, *self._read())
        except ValueError as exc:
            self._show(str(exc))
            return
        self._show(f"Process {original} updated.", ok=True)
        self.reset_form()

    def on_remove(self):
        if not self.selected:
            self._show("Select a process in the table first.")
            return
        pid = self.selected
        try:
            self.manager.remove(pid)
        except ValueError as exc:
            self._show(str(exc))
            return
        self._show(f"Process {pid} removed.", ok=True)
        self.reset_form()

    def clear_all(self):
        if len(self.manager) == 0:
            self._show("There are no processes to clear.")
            return
        if messagebox.askyesno("Clear all processes", "Remove every process from the list?"):
            self.manager.clear()
            self._show("All processes cleared.", ok=True)
            self.reset_form()

    def load_sample(self):
        if len(self.manager) and not messagebox.askyesno(
                "Load sample", "Replace the current processes with the sample workload?"):
            return
        self.manager.replace_all(SAMPLE_WORKLOAD)
        self._show("Sample workload loaded.", ok=True)
        self.reset_form()
