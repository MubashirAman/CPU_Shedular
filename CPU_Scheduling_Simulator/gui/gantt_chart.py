"""Scrollable Gantt chart drawn on a Tkinter canvas."""
import tkinter as tk
from tkinter import ttk

import theme
from theme import C, PROCESS_COLORS


class GanttChart(tk.Frame):
    LEFT = 24
    TOP = 14
    BLOCK_H = 46
    MIN_LABEL_GAP = 26

    def __init__(self, master):
        super().__init__(master, bg=C["card"])
        top = tk.Frame(self, bg=C["card"])
        top.pack(fill="x")
        self.info = tk.Label(top, text="Run a simulation to see the Gantt chart.",
                             font=theme.font(9), fg=C["muted"], bg=C["card"], anchor="w")
        self.info.pack(side="left")
        self.legend = tk.Frame(top, bg=C["card"])
        self.legend.pack(side="right")

        wrap = tk.Frame(self, bg=C["card"])
        wrap.pack(fill="both", expand=True, pady=(6, 0))
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(wrap, bg=C["card"], height=100, highlightthickness=0)
        self.hbar = ttk.Scrollbar(wrap, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=self.hbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.hbar.grid(row=1, column=0, sticky="ew")

        self.segments = []
        self.colors = {}
        self.canvas.bind("<Configure>", lambda _e: self._redraw())

    # ----------------------------------------------------------------- public
    def clear(self):
        self.segments = []
        self.colors = {}
        self.info.configure(text="Run a simulation to see the Gantt chart.")
        self._build_legend()
        self._redraw()

    def draw(self, segments):
        self.segments = list(segments)
        self.colors = {}
        for seg in self.segments:
            if not seg["idle"] and seg["pid"] not in self.colors:
                self.colors[seg["pid"]] = PROCESS_COLORS[len(self.colors) % len(PROCESS_COLORS)]
        self.info.configure(text="Hover over a block for details.")
        self._build_legend()
        self._redraw()

    # ---------------------------------------------------------------- private
    def _build_legend(self):
        for child in self.legend.winfo_children():
            child.destroy()
        entries = list(self.colors.items())
        if any(s["idle"] for s in self.segments):
            entries.append(("Idle", C["idle"]))
        for name, color in entries:
            chip = tk.Frame(self.legend, bg=C["card"])
            chip.pack(side="left", padx=(8, 0))
            tk.Frame(chip, bg=color, width=10, height=10).pack(side="left")
            tk.Label(chip, text=name, bg=C["card"], fg=C["muted"], font=theme.font(8)).pack(side="left", padx=(3, 0))

    def _redraw(self):
        c = self.canvas
        c.delete("all")
        if not self.segments:
            c.configure(scrollregion=(0, 0, 1, 1))
            c.create_text(max(c.winfo_width(), 400) / 2, 45, text="No simulation yet",
                          fill=C["muted"], font=theme.font(11))
            return

        total = self.segments[-1]["end"]
        avail = max(c.winfo_width() - self.LEFT - 30, 500)
        unit = max(12.0, min(80.0, avail / total))          # pixels per time unit
        top, bottom = self.TOP, self.TOP + self.BLOCK_H
        width = self.LEFT + total * unit + 30
        c.configure(scrollregion=(0, 0, max(width, c.winfo_width()), 90))

        for i, seg in enumerate(self.segments):
            x0 = self.LEFT + seg["start"] * unit
            x1 = self.LEFT + seg["end"] * unit
            tag = f"seg{i}"
            if seg["idle"]:
                c.create_rectangle(x0, top, x1, bottom, fill=C["idle"], outline="#94a3b8",
                                   dash=(4, 3), tags=tag)
                label, color = "IDLE", "#475569"
            else:
                c.create_rectangle(x0, top, x1, bottom, fill=self.colors[seg["pid"]],
                                   outline="#ffffff", width=2, tags=tag)
                label, color = seg["pid"], "#ffffff"
            if x1 - x0 >= len(label) * 8 + 8:
                c.create_text((x0 + x1) / 2, (top + bottom) / 2, text=label, fill=color,
                              font=theme.font(10, True), tags=tag)
            c.tag_bind(tag, "<Enter>", lambda _e, s=seg: self._hover(s))
            c.tag_bind(tag, "<Leave>", lambda _e: self.info.configure(text="Hover over a block for details."))

        # time axis: tick at every boundary, label only when there is room
        c.create_line(self.LEFT, bottom + 4, self.LEFT + total * unit, bottom + 4, fill="#94a3b8")
        times = sorted({s["start"] for s in self.segments} | {total})
        last_label_x = -1e9
        for t in times:
            x = self.LEFT + t * unit
            c.create_line(x, bottom + 4, x, bottom + 9, fill="#94a3b8")
            if x - last_label_x >= self.MIN_LABEL_GAP:
                c.create_text(x, bottom + 19, text=str(t), fill=C["text"], font=theme.font(9))
                last_label_x = x

    def _hover(self, seg):
        length = seg["end"] - seg["start"]
        if seg["idle"]:
            text = f"CPU idle: {seg['start']} to {seg['end']}  (duration {length})"
        else:
            text = f"{seg['pid']}: runs from {seg['start']} to {seg['end']}  (duration {length})"
        self.info.configure(text=text)
