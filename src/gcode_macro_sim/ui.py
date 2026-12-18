import tkinter as tk
import queue
import os
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path

from .parser import parse_file
from .engine import Simulator
from .worker import SimulationWorker
from .models import ProgramSet
from .variables import snapshot_values
from .models import variable_value
from .pattern import decode_digits
from .path import decimate


BG, PANEL, INK, DIM, ACCENT = "#101419", "#1b222a", "#edf2f7", "#8a9aaa", "#4de0b2"
MONO = ("Consolas", 16)


class SimulatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Macro A Simulator")
        self.geometry("1600x900")
        self.minsize(1366, 768)
        self.configure(bg=BG)
        self.simulator = Simulator(ProgramSet())
        self.worker = SimulationWorker(self.simulator, self._on_snapshot)
        self.program_rows = []
        self.snapshot = {}
        self.snapshot_queue = queue.Queue()
        self._build()
        sample = Path(__file__).resolve().parents[2] / "All program may mai FS- OA.NC"
        if sample.exists():
            self.after(150, lambda: self.open_paths([str(sample)]))

    def _build(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", font=("Consolas", 14), padding=7)
        style.configure("Treeview", font=("Consolas", 14), rowheight=30, background=PANEL, foreground=INK, fieldbackground=PANEL)
        style.configure("Treeview.Heading", font=("Consolas", 14, "bold"))
        self.columnconfigure(0, weight=1, minsize=320)
        self.columnconfigure(1, weight=1, minsize=370)
        self.columnconfigure(2, weight=2, minsize=580)
        self.rowconfigure(0, weight=1)
        self.left = self._pane(0, "PROGRAM / RUN")
        self.mid = self._pane(1, "VARIABLE WATCH")
        self.right = self._pane(2, "TOOL PATH")
        tk.Button(self.left, text="OPEN NC…", command=self.open_dialog, font=("Consolas", 14), bg="#26333d", fg=INK).pack(fill="x", padx=10, pady=(10, 5))
        self.files_label = tk.Label(self.left, text="No file", bg=PANEL, fg=DIM, font=("Consolas", 14), anchor="w")
        self.files_label.pack(fill="x", padx=12)
        self.programs = tk.Listbox(self.left, font=("Consolas", 16), bg=BG, fg=INK, selectbackground="#116a59", relief="flat", activestyle="none")
        self.programs.pack(fill="both", expand=True, padx=10, pady=6)
        self.programs.bind("<<ListboxSelect>>", self._select)
        controls = tk.Frame(self.left, bg=PANEL); controls.pack(fill="x", padx=8, pady=8)
        for label, command in (("RUN", self._run), ("PAUSE", self._pause), ("STEP", self._step), ("STOP", self._stop)):
            tk.Button(controls, text=label, command=command, font=("Consolas", 14, "bold"), bg="#26333d", fg=INK).pack(side="left", expand=True, fill="x", padx=2)
        self.state_label = tk.Label(self.left, text="READY · Metric IS-B · 0.001 mm", bg=PANEL, fg=ACCENT, font=("Consolas", 14), anchor="w", wraplength=300)
        self.state_label.pack(fill="x", padx=12, pady=(0, 9))
        self.vars = ttk.Treeview(self.mid, columns=("value", "source"), show="tree headings", height=15)
        self.vars.heading("#0", text="Variable"); self.vars.heading("value", text="Value"); self.vars.heading("source", text="Source")
        self.vars.column("#0", width=100); self.vars.column("value", width=100); self.vars.column("source", width=150)
        self.vars.pack(fill="both", expand=True, padx=10, pady=10)
        edit = tk.Frame(self.mid, bg=PANEL); edit.pack(fill="x", padx=9, pady=5)
        self.var_entry = tk.Entry(edit, font=MONO, width=9); self.var_entry.insert(0, "#29"); self.var_entry.pack(side="left", padx=2)
        self.value_entry = tk.Entry(edit, font=MONO, width=9); self.value_entry.insert(0, "10000"); self.value_entry.pack(side="left", padx=2)
        tk.Button(edit, text="SET", command=self._set, font=("Consolas", 14), bg="#26333d", fg=INK).pack(side="left", padx=2)
        tk.Button(edit, text="WATCH +", command=self._watch, font=("Consolas", 14), bg="#26333d", fg=INK).pack(side="left", padx=2)
        tk.Button(edit, text="REMOVE", command=self._unwatch, font=("Consolas", 14), bg="#26333d", fg=INK).pack(side="left", padx=2)
        tk.Button(self.mid, text="CLEAR ALL VARS", command=self._clear, font=("Consolas", 14, "bold"), bg="#5b3032", fg=INK).pack(fill="x", padx=10, pady=(5, 10))
        self.coords = tk.Label(self.right, text="TOOL XYZ  X 0.000   Y 0.000   Z 0.000 mm", bg=PANEL, fg=ACCENT, font=("Consolas", 15), anchor="w")
        self.coords.pack(fill="x", padx=10, pady=8)
        osc = tk.Frame(self.right, bg=PANEL); osc.pack(fill="x", padx=10, pady=(0, 6))
        self.osc_vars = {}
        for axis in "XYZ":
            var = tk.BooleanVar(value=False); self.osc_vars[axis] = var
            tk.Checkbutton(osc, text=axis, variable=var, command=lambda a=axis: self._set_oscillator(a),
                           font=("Consolas", 15, "bold"), bg=PANEL, fg=INK, selectcolor=BG,
                           activebackground=PANEL, activeforeground=INK).pack(side="left", padx=(0, 16))
        tk.Label(osc, text="±200 mm absolute · 50 mm/s", bg=PANEL, fg=DIM, font=("Consolas", 12)).pack(side="left")
        self.pattern_label = tk.Label(self.right, text="", bg=PANEL, fg=DIM, font=("Consolas", 14), anchor="w", wraplength=900)
        self.pattern_label.pack(fill="x", padx=10, pady=(0, 5))
        self.canvas = tk.Canvas(self.right, bg="#0b0e11", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        path_controls = tk.Frame(self.right, bg=PANEL)
        path_controls.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(path_controls, text="ZERO XYZ", command=self._zero_position, font=("Consolas", 14, "bold"), bg="#26333d", fg=INK).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(path_controls, text="CLEAR CANVAS", command=self._clear_path, font=("Consolas", 14, "bold"), bg="#26333d", fg=INK).pack(side="left", expand=True, fill="x", padx=(4, 0))
        self.canvas.bind("<Configure>", lambda _: self._draw_path())
        self.after(100, self._refresh)

    def _pane(self, column, title):
        frame = tk.Frame(self, bg=PANEL, highlightbackground="#303a43", highlightthickness=1)
        frame.grid(row=0, column=column, sticky="nsew", padx=4, pady=4)
        tk.Label(frame, text=title, bg=PANEL, fg=ACCENT, font=("Consolas", 15, "bold"), anchor="w").pack(fill="x", padx=10, pady=(8, 2))
        return frame

    def open_dialog(self):
        files = filedialog.askopenfilenames(filetypes=[("NC programs", "*.NC *.nc"), ("All files", "*.*")])
        if files: self.open_paths(files)

    def open_paths(self, paths):
        try:
            from .models import ProgramSet
            combined = ProgramSet()
            names = []
            for path in paths:
                parsed = parse_file(path); names.append(Path(path).name)
                for p in parsed.ordered:
                    if p.number in combined.programs: raise ValueError(f"Duplicate program :{p.number:04d}")
                    combined.programs[p.number] = p; combined.ordered.append(p)
            self.programs.delete(0, "end")
            self.program_rows = combined.ordered
            for p in combined.ordered: self.programs.insert("end", f"{p.display_id}   {Path(p.source_file).name}")
            self.files_label.config(text=" · ".join(names))
            self.worker.send("LOAD_PROGRAMS", combined)
            if combined.ordered:
                self.programs.selection_set(0); self._select()
            self._refresh_vars()
        except Exception as exc: messagebox.showerror("Open NC", str(exc))

    def _select(self, _event=None):
        if not self.worker: return
        selection = self.programs.curselection()
        if selection: self.worker.send("SELECT", self.program_rows[selection[0]].number)

    def _run(self):
        if self.worker: self.worker.send("RUN")

    def _pause(self):
        if self.worker: self.worker.send("PAUSE")

    def _step(self):
        if self.worker: self.worker.send("STEP")

    def _stop(self):
        if self.worker: self.worker.send("STOP")

    def _clear(self):
        if self.worker: self.worker.send("CLEAR")

    def _clear_path(self):
        if self.worker: self.worker.send("CLEAR_PATH")

    def _zero_position(self):
        if self.worker: self.worker.send("ZERO")

    def _set_oscillator(self, axis):
        if self.worker:
            self.worker.send("SET_OSC_AXIS", axis, self.osc_vars[axis].get())

    def _parse_addr(self): return int(self.var_entry.get().strip().lstrip("#"))

    def _set(self):
        try:
            if self.worker: self.worker.send("SET", self._parse_addr(), int(self.value_entry.get()))
        except ValueError as exc: messagebox.showerror("Set variable", str(exc))

    def _watch(self):
        try:
            if self.worker: self.worker.send("WATCH_ADD", self._parse_addr())
        except ValueError: pass

    def _unwatch(self):
        selected = self.vars.selection()
        if selected and self.worker:
            self.worker.send("WATCH_REMOVE", int(self.vars.item(selected[0], "text").lstrip("#")))

    def _on_snapshot(self, snap): self.snapshot_queue.put(snap)

    def _apply_snapshot(self, snap):
        old_path_revision = self.snapshot.get("path_revision", -1)
        old_xyz = self.snapshot.get("xyz", None)
        self.snapshot = snap
        source = os.path.basename(snap.get("file", ""))
        self.state_label.config(text=f"{snap['status'].upper()} · :{(snap['program'] or 0):04d} · {source}:{snap['line']} · {snap['reason']}")
        x, y, z = snap["xyz"]
        self.coords.config(text=f"TOOL XYZ  X {x/1000:.3f}   Y {y/1000:.3f}   Z {z/1000:.3f} mm")
        for axis, state in zip("XYZ", snap.get("oscillators", ())):
            self.osc_vars[axis].set(state[0])
        selected = snap.get("selected")
        records = snap.get("pattern_metadata", {}).get(selected, ())
        titles = []
        for record in records:
            row = dict(record)
            h = row.get("h")
            parts = [decode_digits(row[a]) for a in ("P", "Q", "R", "I", "J", "K") if a in row and a != "P"]
            if h == 90 and "P" in row: titles.append(decode_digits(row["P"]))
            elif h == 91 and any(parts): titles.append(" / ".join(p for p in parts if p))
        self.pattern_label.config(text=" · ".join(dict.fromkeys(t for t in titles if t)))
        self._refresh_vars()
        if snap.get("path_revision", 0) != old_path_revision or snap["xyz"] != old_xyz:
            self._draw_path()

    def _refresh(self):
        latest = None
        while True:
            try: latest = self.snapshot_queue.get_nowait()
            except queue.Empty: break
        if latest is not None: self._apply_snapshot(latest)
        self._refresh_vars()
        self.after(100, self._refresh)

    def _refresh_vars(self):
        if not self.simulator: return
        self.vars.delete(*self.vars.get_children())
        for n, (value, source) in self.snapshot.get("observed_variables", {}).items():
            self.vars.insert("", "end", text=f"#{n}", values=(value, source))

    def _draw_path(self):
        if not hasattr(self, "canvas"): return
        c = self.canvas; c.delete("all")
        w, h = max(c.winfo_width(), 10), max(c.winfo_height(), 10)
        # Three compact XY/XZ/YZ projections, all derived from the complete stored path.
        segments = decimate(self.snapshot.get("path", ()), 1500)
        current_xyz = self.snapshot.get("xyz", (0, 0, 0))
        for idx, name in enumerate(("XY", "XZ", "YZ")):
            x0, y0 = 14 + idx * (w // 3), 30
            pw, ph = w // 3 - 24, h - 48
            c.create_text(x0 + 4, 12, text=name, anchor="w", fill=ACCENT, font=("Consolas", 14, "bold"))
            c.create_rectangle(x0, y0, x0 + pw, y0 + ph, outline="#34414b")
            c.create_line(x0 + 8, y0 + ph / 2, x0 + pw - 8, y0 + ph / 2, fill="#2a333b")
            c.create_line(x0 + pw / 2, y0 + 8, x0 + pw / 2, y0 + ph - 8, fill="#2a333b")
            if pw <= 30 or ph <= 30:
                continue
            axes = {"XY": (0, 1), "XZ": (0, 2), "YZ": (1, 2)}[name]
            # The three projections share the machine's absolute ±200 mm
            # oscillator limits, so the stop faces line up with the frame.
            scale = 200.0
            k = min(pw / (2 * scale), ph / (2 * scale))
            for seg in segments:
                a = seg.from_xyz_steps; b = seg.to_xyz_steps
                color = "#cf80ff" if seg.provenance == "OSC" else {"rapid": "#4ca3ff", "feed": "#4de0b2", "skip": "#ffb347"}.get(seg.motion_kind, "#cf80ff")
                ax, ay = a[axes[0]] / 1000, a[axes[1]] / 1000
                bx, by = b[axes[0]] / 1000, b[axes[1]] / 1000
                options = {"dash": (5, 3)} if seg.provenance == "COMBINED" else {}
                c.create_line(x0 + pw/2 + ax*k, y0 + ph/2 - ay*k, x0 + pw/2 + bx*k, y0 + ph/2 - by*k, fill=color, width=2, **options)
            tx = x0 + pw/2 + (current_xyz[axes[0]] / 1000) * k
            ty = y0 + ph/2 - (current_xyz[axes[1]] / 1000) * k
            c.create_oval(tx - 6, ty - 6, tx + 6, ty + 6, fill="#ffcf5a", outline="#ffffff", width=2)


if __name__ == "__main__":
    SimulatorApp().mainloop()
