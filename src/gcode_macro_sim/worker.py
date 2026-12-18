import queue
import threading
import time
from collections import deque

from .engine import MotionStopped


class SimulationWorker:
    """Single-owner worker. Commands are serialized at block boundaries."""
    def __init__(self, simulator, on_snapshot):
        self.simulator = simulator
        self.on_snapshot = on_snapshot
        self.commands = queue.Queue()
        self._revision = 0
        self._path_cache_revision = -1
        self._path_cache = ()
        self._deferred_commands = deque()
        self._motion_deadline = None
        self._motion_last_publish = 0.0
        self._exit_requested = False
        self.simulator.motion_wait_hook = self._wait_motion
        self.simulator.dwell_wait_hook = self._wait_motion
        self.simulator.motion_progress_hook = self._publish_motion_progress
        self.simulator.motion_done_hook = self._finish_motion
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _publish_motion_progress(self):
        now = time.monotonic()
        if now - self._motion_last_publish >= 0.05:
            self._publish()
            self._motion_last_publish = now

    def _finish_motion(self):
        self._motion_deadline = None

    def _wait_motion(self, duration_us):
        """Pace one interpolated NC slice and service pause/stop at ≤20 ms."""
        now = time.monotonic()
        if self._motion_deadline is None:
            self._motion_deadline = now
        self._motion_deadline += duration_us / 1_000_000
        while True:
            remaining = self._motion_deadline - time.monotonic()
            if remaining <= 0:
                return
            try:
                name, args = self.commands.get(timeout=min(0.02, remaining))
            except queue.Empty:
                continue
            if name == "PAUSE":
                s = self.simulator.session
                s.status = "paused"
                self._publish()
                paused_at = last_idle = time.monotonic()
                while True:
                    try:
                        name, args = self.commands.get(timeout=0.02)
                    except queue.Empty:
                        now = time.monotonic()
                        self.simulator.advance_idle(max(0, int((now - last_idle) * 1_000_000)))
                        last_idle = now
                        self._publish_motion_progress()
                        continue
                    if name in ("RUN", "RESUME"):
                        now = time.monotonic()
                        self.simulator.advance_idle(max(0, int((now - last_idle) * 1_000_000)))
                        self._motion_deadline += now - paused_at
                        s.status, s.stop_reason = "running", ""
                        self._publish()
                        break
                    if name == "STOP":
                        s.status, s.stop_reason = "stopped", "user stop during motion"
                        self._publish()
                        raise MotionStopped
                    if name == "EXIT":
                        self._exit_requested = True
                        s.status, s.stop_reason = "stopped", "exit"
                        raise MotionStopped
                    if name == "SET_OSC_AXIS":
                        self.simulator.set_oscillator(*args)
                        self._publish()
                        continue
                    if name == "CLEAR_PATH":
                        self.simulator.clear_path()
                        self._publish()
                        continue
                    if name == "ZERO":
                        self.simulator.zero_position()
                        self._publish()
                        continue
                    self._deferred_commands.append((name, args))
                continue
            if name == "STOP":
                s = self.simulator.session
                s.status, s.stop_reason = "stopped", "user stop during motion"
                self._publish()
                raise MotionStopped
            if name == "EXIT":
                self._exit_requested = True
                self.simulator.session.status = "stopped"
                raise MotionStopped
            if name == "SET_OSC_AXIS":
                self.simulator.set_oscillator(*args)
                self._publish()
                continue
            if name == "CLEAR_PATH":
                self.simulator.clear_path()
                self._publish()
                continue
            if name == "ZERO":
                self.simulator.zero_position()
                self._publish()
                continue
            # Other UI operations remain serialized after the active NC block.
            self._deferred_commands.append((name, args))

    def send(self, name, *args):
        self.commands.put((name, args))

    def _publish(self):
        s = self.simulator.session
        from .variables import snapshot_values
        source_file = self.simulator.programs.programs[s.source.program_id].source_file if s.source and s.source.program_id in self.simulator.programs.programs else ""
        if self._path_cache_revision != s.path_revision:
            self._path_cache = tuple(s.path)
            self._path_cache_revision = s.path_revision
        self._revision += 1
        snap = {"revision": self._revision, "status": s.status, "program": s.active_program, "line": s.source.source_line if s.source else 0,
                          "file": source_file,
                          "source_text": s.source.source_text if s.source else "",
                          "xyz": tuple(s.xyz), "xyz_steps": tuple(s.xyz),
                          "nominal_xyz_steps": tuple(s.nominal_xyz_steps),
                          "path": self._path_cache, "path_revision": s.path_revision, "path_count": len(s.path),
                          "executed": s.executed_blocks,
                          "reason": s.stop_reason, "observed_variables": snapshot_values(s), "selected": s.selected_program,
                          "selected_program": s.selected_program, "active_program": s.active_program,
                          "source_file": source_file, "source_line": s.source.source_line if s.source else 0,
                          "simulated_time_ms": s.simulated_time_ms,
                          "machine_time_us": s.machine_clock.machine_time_us, "events": tuple(s.events),
                          "oscillators": tuple((a.enabled, a.offset_substeps, a.direction) for a in s.oscillators),
                          "oscillator_axes": tuple({"enabled": a.enabled, "offset_substeps": a.offset_substeps,
                                                     "direction": a.direction, "lower_stop_substeps": a.lower_stop_substeps,
                                                     "upper_stop_substeps": a.upper_stop_substeps} for a in s.oscillators),
                          "pattern_metadata": {p: tuple(tuple(row.items()) for row in item.get("records", ()))
                                               for p, item in s.pattern_metadata.items()}}
        self.on_snapshot(snap)

    def _loop(self):
        running = False
        last_publish = 0.0
        last_wall = time.monotonic()
        while True:
            processed = False
            was_running = running
            try:
                active_oscillator = self.simulator.session.oscillation_active
                if self._deferred_commands:
                    name, args = self._deferred_commands.popleft()
                else:
                    name, args = self.commands.get(timeout=0.02 if running or active_oscillator else None)
                if not was_running:
                    self.simulator.advance_idle(max(0, int((time.monotonic() - last_wall) * 1_000_000)))
                processed = True
                if name == "RUN":
                    s = self.simulator.session
                    if running:
                        pass
                    elif s.status == "paused":
                        s.stop_reason = ""
                        running = True
                    else:
                        self.simulator.select(s.selected_program)
                        running = True
                    s.status = "running"
                elif name == "PAUSE":
                    running = False; self.simulator.session.status = "paused"; self._publish()
                elif name == "STOP":
                    running = False; self.simulator.session.status = "stopped"; self._publish()
                elif name == "STEP": self.simulator.step(); self._publish()
                elif name == "SELECT": self.simulator.select(*args); self._publish()
                elif name == "SET":
                    if running: raise ValueError("Pause or stop before setting variables")
                    self.simulator.set(*args); self._publish()
                elif name == "CLEAR": running = False; self.simulator.clear(); self._publish()
                elif name == "CLEAR_PATH": self.simulator.clear_path(); self._publish()
                elif name == "ZERO": self.simulator.zero_position(); self._publish()
                elif name == "LOAD_PROGRAMS":
                    self.simulator.load_programs(*args)
                    self._publish()
                elif name == "SET_OSC_AXIS":
                    self.simulator.set_oscillator(*args)
                    self._publish()
                elif name == "WATCH_ADD":
                    self.simulator.value(args[0])
                    self.simulator.session.manual_watch.add(args[0]); self._publish()
                elif name == "WATCH_REMOVE": self.simulator.session.manual_watch.discard(args[0]); self._publish()
                elif name == "EXIT": return
            except queue.Empty:
                if not was_running:
                    self.simulator.advance_idle(max(0, int((time.monotonic() - last_wall) * 1_000_000)))
            except Exception as exc:
                self.simulator.session.stop_reason = str(exc)
                self._publish()
            now = time.monotonic()
            if running:
                s = self.simulator.session
                s.status = "running"
                self.simulator.step()
                if self._exit_requested:
                    return
                if s.status == "paused" and s.stop_reason == "":
                    s.status = "running"
                if s.status != "running":
                    running = False
                    processed = True
            last_wall = time.monotonic()  # avoid counting elapsed playback time again as idle
            if running or self.simulator.session.oscillation_active:
                publish_due = now - last_publish >= 0.05
            else:
                publish_due = False
            if publish_due or processed:
                self._publish(); last_publish = now
