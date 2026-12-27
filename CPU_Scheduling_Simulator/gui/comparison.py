"""Algorithm comparison page: table, bar charts and a written analysis."""
import tkinter as tk
from tkinter import messagebox, ttk

import theme
from dashboard import parse_quantum
from scheduler_bridge import SchedulerError, run_algorithm
from theme import ALGO_COLORS, C, Card, FlatButton, make_table

ORDER = ["FCFS", "SJF", "Round Robin", "Priority"]
SHORT = {"FCFS": "FCFS", "SJF": "SJF", "Round Robin": "RR", "Priority": "Priority"}
EPS = 1e-9


class BarChart(tk.Canvas):
    """Simple bar chart with one bar per algorithm; the best bar(s) are highlighted."""

    def __init__(self, master, title, lower_is_better, fmt="{:.2f}"):
        super().__init__(master, bg=C["card"], highlightthickness=0, height=150)
        self.title = title
        self.lower_is_better = lower_is_better
        self.fmt = fmt
        self.data = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_data(self, data):
        self.data = data
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_text(6, 4, text=self.title, anchor="nw", fill=C["text"], font=theme.font(10, True))
        values = [v for _, v in self.data]
        tie = bool(values) and max(values) - min(values) < EPS
        arrow = "lower is better" if self.lower_is_better else "higher is better"
        if tie:
            arrow += "  -  all equal"
        self.create_text(6, 21, text=arrow, anchor="nw", fill=C["muted"], font=theme.font(8))
        if not self.data:
            self.create_text(w / 2, h / 2 + 8, text="Run a comparison", fill=C["muted"], font=theme.font(9))
            return
        left, right, top, bottom = 10, w - 10, 62, h - 24
        best = min(values) if self.lower_is_better else max(values)
        maxv = max(values) or 1.0
        slot = (right - left) / len(self.data)
        bar_w = min(54, slot * 0.6)
        for i, (name, value) in enumerate(self.data):
            cx = left + slot * i + slot / 2
            bar_h = max((bottom - top) * value / maxv, 1)
            is_best = (not tie) and abs(value - best) < EPS
            self.create_rectangle(cx - bar_w / 2, bottom - bar_h, cx + bar_w / 2, bottom,
                                  fill=ALGO_COLORS[name], outline=C["success"] if is_best else "",
                                  width=3 if is_best else 0)
            self.create_text(cx, bottom - bar_h - 3, text=self.fmt.format(value), anchor="s",
                             fill=C["text"], font=theme.font(9, True))
            if is_best:
                self.create_text(cx, bottom - bar_h - 17, text="BEST", anchor="s",
                                 fill=C["success"], font=theme.font(7, True))
            self.create_text(cx, bottom + 5, text=SHORT[name], anchor="n", fill=C["muted"], font=theme.font(9))
        self.create_line(left, bottom, right, bottom, fill="#94a3b8")


class ComparisonPage(tk.Frame):
    def __init__(self, master, manager):
        super().__init__(master, bg=C["bg"])
        self.manager = manager
        self.quantum = tk.StringVar(value="2")

        self.grid_columnconfigure(0, weight=1, uniform="cols")
        self.grid_columnconfigure(1, weight=1, uniform="cols")
        self.grid_rowconfigure(2, weight=1)

        head = tk.Frame(self, bg=C["bg"])
        head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        tk.Label(head, text="Algorithm Comparison", bg=C["bg"], fg=C["text"],
                 font=theme.font(20, True)).pack(side="left")

        bar = Card(self)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        row = tk.Frame(bar.body, bg=C["card"])
        row.pack(fill="x")
        tk.Label(row, text="Round Robin time quantum:", bg=C["card"], fg=C["muted"],
                 font=theme.font(9)).pack(side="left")
        ttk.Entry(row, textvariable=self.quantum, width=5, justify="center").pack(side="left", padx=6)
        FlatButton(row, "Run Comparison", self.run, "primary").pack(side="left", padx=(10, 0))
        self.status = tk.Label(row, text="Uses the processes from the Simulator page.", bg=C["card"],
                               fg=C["muted"], font=theme.font(9))
        self.status.pack(side="left", padx=14)

        left = tk.Frame(self, bg=C["bg"])
        left.grid(row=2, column=0, sticky="nsew", padx=(0, 8), pady=10)
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        table_card = Card(left, title="Comparison Table")
        table_card.grid(row=0, column=0, sticky="ew")
        frame, self.table = make_table(table_card.body, [
            ("algo", "Algorithm", 100), ("wt", "Avg Wait", 64), ("tat", "Avg Turnaround", 106),
            ("rt", "Avg Resp.", 68), ("util", "CPU Util.", 70), ("tput", "Throughput", 78)],
            height=4, scrollbar=False)
        frame.pack(fill="x")

        analysis = Card(left, title="Analysis")
        analysis.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        self.text = tk.Text(analysis.body, wrap="word", bg=C["card"], fg=C["text"], relief="flat",
                            font=theme.font(10), height=10, padx=2, pady=2, cursor="arrow", highlightthickness=0)
        sb = ttk.Scrollbar(analysis.body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        self.text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.text.tag_configure("h", font=theme.font(10, True), spacing3=4)
        self.text.tag_configure("good", foreground=C["success"], font=theme.font(10, True))
        self.text.tag_configure("note", foreground=C["muted"], spacing1=3)
        self._set_text([("Run a comparison to see which algorithm performs best on your workload.", "note")])

        charts = Card(self, title="Performance Charts")
        charts.grid(row=2, column=1, sticky="nsew", pady=10)
        charts.body.grid_columnconfigure(0, weight=1, uniform="c")
        charts.body.grid_columnconfigure(1, weight=1, uniform="c")
        charts.body.grid_rowconfigure(0, weight=1, uniform="r")
        charts.body.grid_rowconfigure(1, weight=1, uniform="r")
        self.charts = {
            "wt": BarChart(charts.body, "Avg Waiting Time", True),
            "tat": BarChart(charts.body, "Avg Turnaround Time", True),
            "util": BarChart(charts.body, "CPU Utilization (%)", False),
            "tput": BarChart(charts.body, "Throughput (jobs/unit)", False, "{:.4f}"),
        }
        for i, key in enumerate(("wt", "tat", "util", "tput")):
            self.charts[key].grid(row=i // 2, column=i % 2, sticky="nsew", padx=3, pady=3)

        manager.subscribe(lambda kind: kind == "structure" and self.clear())

    # --------------------------------------------------------------- behaviour
    def clear(self):
        self.table.delete(*self.table.get_children())
        for chart in self.charts.values():
            chart.set_data([])
        self.status.configure(text="Process list changed. Run the comparison again.")
        self._set_text([("Run a comparison to see which algorithm performs best on your workload.", "note")])

    def run(self):
        processes = self.manager.snapshot()
        if not processes:
            messagebox.showwarning("No processes", "Add at least one process on the Simulator page first.")
            return
        try:
            quantum = parse_quantum(self.quantum.get())
        except ValueError as exc:
            messagebox.showerror("Invalid time quantum", str(exc))
            return
        results = {}
        try:
            for name in ORDER:
                results[name] = run_algorithm(name, processes, quantum if name == "Round Robin" else None)
        except SchedulerError as exc:
            messagebox.showerror("Comparison failed", str(exc))
            return
        self.render(results, quantum, len(processes))

    def render(self, results, quantum, count):
        self.table.delete(*self.table.get_children())
        for i, name in enumerate(ORDER):
            m = results[name]["metrics"]
            self.table.insert("", "end", tags=("odd",) if i % 2 else (),
                              values=(name, f"{m['avg_waiting']:.2f}", f"{m['avg_turnaround']:.2f}",
                                      f"{m['avg_response']:.2f}", f"{m['cpu_utilization']:.2f}%",
                                      f"{m['throughput']:.4f}"))

        def series(key):
            return [(n, results[n]["metrics"][key]) for n in ORDER]

        self.charts["wt"].set_data(series("avg_waiting"))
        self.charts["tat"].set_data(series("avg_turnaround"))
        self.charts["util"].set_data(series("cpu_utilization"))
        self.charts["tput"].set_data(series("throughput"))
        self.status.configure(text=f"{count} processes compared (Round Robin quantum = {quantum}).")
        self._set_text(self._analysis(results))

    def _winners(self, results, key, lower_is_better):
        values = {n: results[n]["metrics"][key] for n in ORDER}
        best = min(values.values()) if lower_is_better else max(values.values())
        return [n for n in ORDER if abs(values[n] - best) < EPS], best, values

    def _analysis(self, results):
        parts = [("Best result per metric (for THIS workload)\n", "h")]
        specs = [("avg_waiting", True, "Lowest average waiting time", "{:.2f}"),
                 ("avg_turnaround", True, "Lowest average turnaround time", "{:.2f}"),
                 ("avg_response", True, "Lowest average response time", "{:.2f}"),
                 ("cpu_utilization", False, "Highest CPU utilization", "{:.2f}%"),
                 ("throughput", False, "Highest throughput", "{:.4f}")]
        flat = {}
        for key, lower, label, fmt in specs:
            winners, best, values = self._winners(results, key, lower)
            flat[key] = len(winners) == len(ORDER)
            if flat[key]:
                parts.append((f"- {label}: all four algorithms tie ({fmt.format(best)}).\n", ""))
            else:
                parts.append((f"- {label}: ", ""))
                parts.append((", ".join(winners), "good"))
                parts.append((f" ({fmt.format(best)})\n", ""))

        parts.append(("\nHow to read this\n", "h"))
        notes = []
        if flat["cpu_utilization"] and flat["throughput"]:
            notes.append("CPU utilization and throughput are identical because all four algorithms are "
                         "work-conserving: the CPU only idles when no process has arrived, so the total "
                         "finishing time is the same. Choose between them using waiting, turnaround and response time.")
        notes.append("No algorithm is best in every situation. SJF usually minimises average waiting time "
                     "but needs burst times in advance and can starve long jobs. Round Robin gives the "
                     "fastest first response and fairness, but more context switches and often a higher "
                     "average waiting time. Priority favours important work and can starve low-priority "
                     "processes. FCFS is simple but suffers from the convoy effect.")
        notes.append("Results change with the arrival times, burst times, priorities and time quantum, so "
                     "try different workloads.")
        for note in notes:
            parts.append((note + "\n", "note"))
        return parts

    def _set_text(self, parts):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for content, tag in parts:
            self.text.insert("end", content, tag)
        self.text.configure(state="disabled")
