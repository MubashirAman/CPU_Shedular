"""Paging and page-replacement simulator for OS memory management."""
import tkinter as tk
from tkinter import messagebox, ttk

import theme
from theme import C, Card, FlatButton, make_table


class PagingPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        tk.Label(self, text="Paging / Memory Management", bg=C["bg"], fg=C["text"],
                 font=theme.font(18, True)).pack(anchor="w", pady=(0, 8))
        tk.Label(self, text=("Paging divides a process into fixed-size pages and physical memory into "
                             "equal-size frames. This page translates logical addresses and simulates "
                             "FIFO or LRU page replacement."), bg=C["bg"], fg=C["muted"],
                 font=theme.font(9), wraplength=900, justify="left").pack(anchor="w", pady=(0, 10))

        # Address translation panel (logical address -> physical address).
        translation = Card(self, title="Address Translation")
        translation.pack(fill="x", pady=(0, 10))
        tk.Label(translation.body,
                 text="Provide logical address, page size and page-table frame numbers.",
                 bg=C["card"], fg=C["muted"], font=theme.font(9)).pack(anchor="w", pady=(0, 12))

        address_grid = tk.Frame(translation.body, bg=C["card"])
        address_grid.pack(fill="x")
        self.logical_address = tk.StringVar(value="1733")
        self.translation_page_size = tk.StringVar(value="256")
        self.page_table_input = tk.StringVar(value="5,2,8,1,6,3,9")

        left = tk.Frame(address_grid, bg=C["card"])
        left.pack(side="left", fill="x", expand=True, padx=(0, 10))
        right = tk.Frame(address_grid, bg=C["card"])
        right.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Logical Address", bg=C["card"], fg=C["muted"],
                 font=theme.font(9, True)).pack(anchor="w", pady=(0, 5))
        ttk.Entry(left, textvariable=self.logical_address).pack(fill="x")
        tk.Label(right, text="Page Size (bytes)", bg=C["card"], fg=C["muted"],
                 font=theme.font(9, True)).pack(anchor="w", pady=(0, 5))
        ttk.Entry(right, textvariable=self.translation_page_size).pack(fill="x")

        table_entry = tk.Frame(translation.body, bg=C["card"])
        table_entry.pack(fill="x", pady=(14, 0))
        tk.Label(table_entry, text="Page Table (frame numbers)", bg=C["card"],
                 fg=C["muted"], font=theme.font(9, True)).pack(anchor="w", pady=(0, 5))
        ttk.Entry(table_entry, textvariable=self.page_table_input).pack(fill="x")
        tk.Label(table_entry, text="Use comma-separated frame numbers. Use null for an unmapped page.",
                 bg=C["card"], fg=C["muted"], font=theme.font(8)).pack(anchor="w", pady=(5, 0))
        FlatButton(translation.body, "Translate Address  ➜", self.translate_address,
                   "primary").pack(anchor="w", pady=(14, 2))

        self.translation_result = Card(self, title="Address Translation Result")
        self.translation_result.pack(fill="x", pady=(0, 10))
        self.translation_details = tk.Label(self.translation_result.body,
            text="Enter an address and page table, then select Translate Address.",
            bg=C["card"], fg=C["muted"], font=theme.font(9), justify="left", anchor="w")
        self.translation_details.pack(fill="x", pady=4)


    def translate_address(self):
        try:
            logical = int(self.logical_address.get().strip())
            page_size = int(self.translation_page_size.get().strip())
            if logical < 0:
                raise ValueError("Logical address must be zero or greater.")
            if page_size <= 0:
                raise ValueError("Page size must be a positive integer.")
            raw_entries = [item.strip() for item in self.page_table_input.get().split(",")]
            if not raw_entries or any(item == "" for item in raw_entries):
                raise ValueError("Enter comma-separated frame numbers in the page table.")
            page_table = []
            for item in raw_entries:
                if item.lower() in ("null", "none", "-"):
                    page_table.append(None)
                else:
                    frame = int(item)
                    if frame < 0:
                        raise ValueError("Frame numbers cannot be negative.")
                    page_table.append(frame)
            page_number, offset = divmod(logical, page_size)
            if page_number >= len(page_table):
                raise ValueError(
                    f"Page {page_number} is outside the page table. "
                    f"The table contains pages 0 to {len(page_table) - 1}."
                )
            frame_number = page_table[page_number]
            if frame_number is None:
                self.translation_details.configure(
                    text=f"Logical Address: {logical}\\nPage Number: {page_number}\\n"
                         f"Offset: {offset}\\nFrame Number: Not mapped\\n"
                         "PAGE FAULT: This page has no frame assigned.",
                    fg=C["danger"])
                return
            physical = frame_number * page_size + offset
            self.translation_details.configure(
                text=f"Logical Address: {logical}\\nPage Number: {page_number}\\n"
                     f"Offset: {offset}\\nFrame Number: {frame_number}\\n"
                     f"Physical Address: {physical}\\n\\n"
                     f"Formula: (Frame × Page Size) + Offset = "
                     f"({frame_number} × {page_size}) + {offset} = {physical}",
                fg=C["text"])
        except ValueError as exc:
            messagebox.showerror("Address translation error", str(exc))

    def load_example(self):
        self.process_size.set("100"); self.page_size.set("10"); self.frame_count.set("4")
        self.reference.set("0 1 2 3 0 1 4 0 1 2 3 4"); self.algorithm.set("FIFO")
        self.run()

    def run(self):
        try:
            size, page_size, capacity = int(self.process_size.get()), int(self.page_size.get()), int(self.frame_count.get())
            if size < 1 or page_size < 1 or capacity < 1:
                raise ValueError("Process size, page size and frame count must be positive integers.")
            pages = (size + page_size - 1) // page_size
            refs = [int(x) for x in self.reference.get().replace(",", " ").split()]
            if not refs:
                raise ValueError("Enter at least one page number in the reference string.")
            if any(x < 0 or x >= pages for x in refs):
                raise ValueError(f"Page numbers must be from 0 to {pages - 1} for this process.")
        except ValueError as exc:
            messagebox.showerror("Invalid paging input", str(exc)); return

        frames = []
        last_used = {}
        faults = hits = 0
        self.table.delete(*self.table.get_children())
        for step, page in enumerate(refs, 1):
            if page in frames:
                hits += 1; status = "HIT"
            else:
                faults += 1; status = "PAGE FAULT"
                if len(frames) < capacity:
                    frames.append(page)
                else:
                    if self.algorithm.get() == "FIFO":
                        victim = frames.pop(0)
                    else:
                        victim = min(frames, key=lambda x: last_used.get(x, -1))
                        frames.remove(victim)
                    frames.append(page)
            last_used[page] = step
            self.table.insert("", "end", values=(step, page, "  ".join(map(str, frames)), status),
                              tags=("fault" if status == "PAGE FAULT" else "hit",))
        self.table.tag_configure("fault", foreground="#dc2626")
        self.table.tag_configure("hit", foreground="#15803d")
        self.summary.configure(text=f"{self.algorithm.get()}  |  Page faults: {faults}  |  Hits: {hits}  |  "
                                    f"Hit ratio: {hits / len(refs) * 100:.1f}%  |  Pages: {pages}")
        table = ", ".join(f"Page {i} → Frame {frames.index(i)}" for i in sorted(set(refs)) if i in frames)
        self.mapping.configure(text=f"Pages required: {pages}  |  Last resident-page snapshot: {table or 'No pages resident'}\n"
                                     f"Logical address = (page number × page size) + offset. "
                                     f"Valid offsets: 0 to {page_size - 1}; final page may be partially used.")
