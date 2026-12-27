#!/usr/bin/env python3
"""CPU Scheduling Simulator - main window.

Run with:  python3 gui/app.py      (or  make run  /  ./run.sh)
"""
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

sys.path.insert(0, str(Path(__file__).resolve().parent))

import scheduler_bridge as bridge  # noqa: E402
import theme  # noqa: E402
from comparison import ComparisonPage  # noqa: E402
from dashboard import Dashboard  # noqa: E402
from process_manager import ProcessManager  # noqa: E402
from paging import PagingPage  # noqa: E402
from theme import C, Card, FlatButton  # noqa: E402

HELP_SECTIONS = [
    ("How to use", [
        "1. On the Simulator page add processes (ID, arrival time, burst time, priority) or click Load Sample.",
        "2. Choose an algorithm. For Round Robin enter a time quantum.",
        "3. Click Run Simulation to see the metrics, the results table and the Gantt chart.",
        "4. Click Compare Algorithms to run the same processes through all four algorithms.",
        "5. Open Paging to configure page size and frames, then simulate FIFO or LRU replacement.",
    ]),
    ("FCFS - First Come First Served", [
        "Non-preemptive. The process that arrives first runs first, to completion. Simple and fair in arrival "
        "order, but a long process can delay many short ones (convoy effect).",
    ]),
    ("SJF - Shortest Job First (non-preemptive)", [
        "When the CPU is free, the arrived process with the smallest burst time runs next. Gives the lowest "
        "average waiting time among non-preemptive algorithms, but long processes may starve and burst times "
        "must be known. Ties: earlier arrival, then input order.",
    ]),
    ("Round Robin", [
        "Preemptive. Each process runs for at most one time quantum, then returns to the back of the ready queue. "
        "Good response time and fairness; a very small quantum causes many context switches, a very large "
        "quantum behaves like FCFS. Processes arriving while another runs are queued before the preempted one.",
    ]),
    ("Priority Scheduling (non-preemptive)", [
        "LOWER number = HIGHER priority (0 is the most urgent). When the CPU is free the arrived process with "
        "the best priority runs. Ties: earlier arrival, then input order. Low-priority processes can starve.",
    ]),
    ("Paging / Memory Management", [
        "Paging divides a process into fixed-size pages and physical memory into equal-size frames. A page fault occurs when a referenced page is not resident in memory. The Paging page supports FIFO (replace the page loaded earliest) and LRU (replace the page least recently used), and reports hits, faults and hit ratio.",
    ]),
    ("Metrics", [
        "Completion = time the process finishes.  Turnaround = Completion - Arrival.  Waiting = Turnaround - Burst.  "
        "Response = first CPU time - Arrival.  CPU utilization = busy time / total time (timeline starts at 0).  "
        "Throughput = processes completed / total time.",
    ]),
]


class HelpPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        tk.Label(self, text="Help & Theory", bg=C["bg"], fg=C["text"], font=theme.font(20, True)).pack(anchor="w")
        card = Card(self)
        card.pack(fill="both", expand=True, pady=10)
        text = tk.Text(card.body, wrap="word", bg=C["card"], fg=C["text"], relief="flat", padx=6, pady=6,
                       font=theme.font(10), highlightthickness=0, cursor="arrow", spacing2=3)
        text.pack(fill="both", expand=True)
        text.tag_configure("h", font=theme.font(12, True), spacing1=10, spacing3=4, foreground=C["primary"])
        for heading, paragraphs in HELP_SECTIONS:
            text.insert("end", heading + "\n", "h")
            for para in paragraphs:
                text.insert("end", para + "\n")
        text.configure(state="disabled")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CPU Scheduling Simulator")
        width = min(1280, self.winfo_screenwidth() - 40)
        height = min(900, self.winfo_screenheight() - 80)
        self.geometry(f"{width}x{height}+20+20")
        self.minsize(1000, 640)
        theme.init_theme(self)

        self.manager = ProcessManager()

        sidebar = tk.Frame(self, bg=C["sidebar"], width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="CPU Scheduler", bg=C["sidebar"], fg="#ffffff",
                 font=theme.font(14, True)).pack(anchor="w", padx=18, pady=(22, 0))
        tk.Label(sidebar, text="Operating Systems Lab", bg=C["sidebar"], fg="#94a3b8",
                 font=theme.font(9)).pack(anchor="w", padx=18, pady=(0, 22))

        self.content = tk.Frame(self, bg=C["bg"])
        self.content.pack(side="left", fill="both", expand=True, padx=18, pady=16)

        self.pages = {
            "simulator": Dashboard(self.content, self.manager, self.open_compare),
            "compare": ComparisonPage(self.content, self.manager),
            "help": HelpPage(self.content),
            "paging": PagingPage(self.content),
        }
        self.nav = {}
        for key, label in (("simulator", "Simulator"), ("compare", "Compare Algorithms"), ("paging", "Paging"), ("help", "Help & Theory")):
            btn = FlatButton(sidebar, label, lambda k=key: self.show(k), "nav", anchor="w", padx=18, pady=10)
            btn.pack(fill="x")
            self.nav[key] = btn

        self.engine_status = tk.Label(sidebar, text="", bg=C["sidebar"], fg="#94a3b8",
                                      font=theme.font(8), anchor="w", justify="left", wraplength=160)
        self.engine_status.pack(side="bottom", anchor="w", padx=18, pady=14)
        tk.Label(sidebar, text="Namal University Mianwali", bg=C["sidebar"], fg="#64748b",
                 font=theme.font(8)).pack(side="bottom", anchor="w", padx=18)

        self.show("simulator")
        self.after(150, self.check_engine)

    def show(self, key):
        for name, page in self.pages.items():
            page.pack_forget()
            self.nav[name].set_kind("nav_active" if name == key else "nav")
        self.pages[key].pack(fill="both", expand=True)

    def open_compare(self):
        self.show("compare")
        if len(self.manager):
            self.pages["compare"].run()

    def check_engine(self):
        try:
            bridge.ensure_built()
            self.engine_status.configure(text="C engines: compiled and ready")
        except bridge.SchedulerError as exc:
            self.engine_status.configure(text="C engines: build failed", fg="#fca5a5")
            messagebox.showerror("Could not build the C scheduling engines", str(exc))


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
