"""Main simulator page: algorithm selection, processes, results and Gantt chart."""
import tkinter as tk
from tkinter import messagebox, ttk

import theme
from gantt_chart import GanttChart
from process_manager import ProcessPanel, parse_int
from scheduler_bridge import ALGORITHMS, SchedulerError, run_algorithm
from theme import C, Card, FlatButton, MetricCard, make_table

HINTS = {
    "FCFS": "Runs processes in arrival order (non-preemptive).",
    "SJF": "Shortest burst among arrived processes runs next (non-preemptive).",
    "Round Robin": "Each process runs one quantum per turn, then rejoins the queue.",
    "Priority": "Best priority runs next: lower number = higher priority (non-preemptive).",
}


def parse_quantum(text):
    return parse_int(text, "Time quantum", 1, "Time quantum must be at least 1.")


class Dashboard(tk.Frame):
    def __init__(self, master, manager, on_compare):
        super().__init__(master, bg=C["bg"])
        self.manager = manager
        self.on_compare = on_compare
        self.algo = tk.StringVar(value="FCFS")
        self.quantum = tk.StringVar(value="2")

        self.grid_columnconfigure(0, weight=0, minsize=420)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        head = tk.Frame(self, bg=C["bg"])
        head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        tk.Label(head, text="CPU Scheduling Simulator", bg=C["bg"], fg=C["text"],
                 font=theme.font(18, True)).pack(side="left")
        self.status = tk.Label(head, text="", bg=C["bg"], fg=C["muted"], font=theme.font(9))
        self.status.pack(side="right")

        self._build_algorithm_card()

        self.panel = ProcessPanel(self, manager)
        self.panel.grid(row=2, column=0, sticky="nsew", padx=(0, 10), pady=10)
        self._build_results_card()

        gantt_card = Card(self, title="Gantt Chart")
        gantt_card.grid(row=3, column=0, columnspan=2, sticky="ew")
        self.gantt = GanttChart(gantt_card.body)
        self.gantt.pack(fill="both", expand=True)

        manager.subscribe(self._on_manager_change)
        self.select_algorithm("FCFS")

    # ------------------------------------------------------------------- UI
    def _build_algorithm_card(self):
        card = Card(self)
        card.grid(row=1, column=0, columnspan=2, sticky="ew")
        body = card.body

        row = tk.Frame(body, bg=C["card"])
        row.pack(fill="x")
        self.algo_buttons = {}
        for name in ALGORITHMS:
            btn = FlatButton(row, name, lambda n=name: self.select_algorithm(n), "choice")
            btn.pack(side="left", padx=(0, 6))
            self.algo_buttons[name] = btn

        tk.Label(row, text="Time quantum:", bg=C["card"], fg=C["muted"],
                 font=theme.font(9)).pack(side="left", padx=(16, 4))
        self.quantum_entry = ttk.Entry(row, textvariable=self.quantum, width=5, justify="center")
        self.quantum_entry.pack(side="left")

        self.hint = tk.Label(row, text="", bg=C["card"], fg=C["muted"], font=theme.font(9), anchor="w")
        self.hint.pack(side="left", padx=(16, 0))

        controls = tk.Frame(body, bg=C["card"])
        controls.pack(fill="x", pady=(8, 0))
        FlatButton(controls, "Run Simulation", self.run, "primary").pack(side="left")
        FlatButton(controls, "Reset", self.reset, "secondary").pack(side="left", padx=6)
        FlatButton(controls, "Clear Processes", self.panel_clear, "danger").pack(side="left")
        FlatButton(controls, "Compare Algorithms", self.on_compare, "success").pack(side="left", padx=6)

    def _build_results_card(self):
        card = Card(self, title="Simulation Results")
        card.grid(row=2, column=1, sticky="nsew", pady=10)
        body = card.body

        tiles = tk.Frame(body, bg=C["card"])
        tiles.pack(fill="x", pady=(0, 8))
        specs = [("avg_wt", "Avg Waiting", "#3b82f6"), ("avg_tat", "Avg Turnaround", "#10b981"),
                 ("avg_rt", "Avg Response", "#06b6d4"), ("util", "CPU Util.", "#f59e0b"),
                 ("tput", "Throughput", "#8b5cf6"), ("total", "Total Time", "#ef4444")]
        self.tiles = {}
        for col, (key, caption, accent) in enumerate(specs):
            tiles.grid_columnconfigure(col, weight=1, uniform="tiles")
            tile = MetricCard(tiles, caption, accent)
            tile.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 4, 0))
            self.tiles[key] = tile

        frame, self.results = make_table(body, [
            ("pid", "PID", 60), ("arrival", "Arrival", 65), ("burst", "Burst", 60),
            ("priority", "Priority", 65), ("start", "Start", 55), ("completion", "Completion", 85),
            ("turnaround", "Turnaround", 85), ("waiting", "Waiting", 65)], height=6)
        frame.pack(fill="both", expand=True)
        self.clear_results()

    # -------------------------------------------------------------- behaviour
    def select_algorithm(self, name):
        self.algo.set(name)
        for n, btn in self.algo_buttons.items():
            btn.set_kind("choice_active" if n == name else "choice")
        self.quantum_entry.configure(state="normal" if name == "Round Robin" else "disabled")
        self.hint.configure(text=HINTS[name])

    def panel_clear(self):
        self.panel.clear_all()

    def _on_manager_change(self, kind):
        if kind == "structure":
            self.clear_results()

    def clear_results(self):
        for tile in self.tiles.values():
            tile.set("-")
        self.results.delete(*self.results.get_children())
        if hasattr(self, "gantt"):
            self.gantt.clear()
        self.status.configure(text="")

    def reset(self):
        self.manager.reset_remaining()
        self.clear_results()
        self.status.configure(text="Simulation reset.")

    def run(self):
        processes = self.manager.snapshot()
        if not processes:
            messagebox.showwarning("No processes", "Add at least one process before running a simulation.")
            return
        algorithm = self.algo.get()
        quantum = None
        if algorithm == "Round Robin":
            try:
                quantum = parse_quantum(self.quantum.get())
            except ValueError as exc:
                messagebox.showerror("Invalid time quantum", str(exc))
                return
        try:
            result = run_algorithm(algorithm, processes, quantum)
        except SchedulerError as exc:
            messagebox.showerror("Simulation failed", str(exc))
            return
        self.show_result(result)

    def show_result(self, result):
        m = result["metrics"]
        self.tiles["avg_wt"].set(f"{m['avg_waiting']:.2f}")
        self.tiles["avg_tat"].set(f"{m['avg_turnaround']:.2f}")
        self.tiles["avg_rt"].set(f"{m['avg_response']:.2f}")
        self.tiles["util"].set(f"{m['cpu_utilization']:.2f}%")
        self.tiles["tput"].set(f"{m['throughput']:.4f}")
        self.tiles["total"].set(str(m["total_time"]))

        self.results.delete(*self.results.get_children())
        for i, p in enumerate(result["processes"]):
            self.results.insert("", "end", tags=("odd",) if i % 2 else (),
                                values=(p["pid"], p["arrival"], p["burst"], p["priority"], p["start"],
                                        p["completion"], p["turnaround"], p["waiting"]))
        self.gantt.draw(result["gantt"])
        self.manager.set_remaining_zero()      # every process has now finished
        extra = f", quantum {result['quantum']}" if result["quantum"] else ""
        self.status.configure(text=f"{result['algorithm']}{extra}: {len(result['processes'])} processes "
                                   f"finished at t = {m['total_time']}")
