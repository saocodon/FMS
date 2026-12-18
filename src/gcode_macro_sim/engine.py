from .models import (ARGUMENT_FLAG_VARS, ARGUMENT_VALUE_VARS, CallFrame,
                     MotionSegment, Session, variable_value)
from .numeric import coordinate_operand, direct_variable, read_operand, trunc_div
from .variables import record_derived_changes, record_system_change, set_variable
from .pattern import record_pattern
from .oscillation import advance_phase, offset_steps, round_position
from .path import append_or_merge


class SimulationError(RuntimeError):
    def __init__(self, message, kind="unsupported"):
        super().__init__(message)
        self.kind = kind


class MotionStopped(Exception):
    """Internal signal used when STOP interrupts a real-time NC move."""


class Simulator:
    def __init__(self, programs):
        self.programs = programs
        self.session = Session()
        self.motion_wait_hook = None
        self.dwell_wait_hook = None
        self.motion_progress_hook = None
        self.motion_done_hook = None
        self._active_motion = None

    def load_programs(self, programs):
        """Replace imported NC programs while retaining the machine session."""
        selected = self.session.selected_program
        self.programs = programs
        if selected not in programs.programs:
            self.session.selected_program = None
            self.session.active_program = None
            self.session.pc = 0

    def set_oscillator(self, axis, enabled):
        axis = "XYZ".index(str(axis).upper())
        s = self.session
        state = s.oscillators[axis]
        enabled = bool(enabled)
        if state.enabled == enabled:
            return
        if enabled:
            # Re-enable from the current physical position. Keep the last
            # direction so toggling a checkbox cannot reset the reversal phase.
            state.enabled, state.offset_substeps = True, 0
        else:
            s.nominal_xyz_steps[axis] += offset_steps(state.offset_substeps)
            state.enabled, state.offset_substeps = False, 0
        s.oscillation_active = any(a.enabled for a in s.oscillators)
        self._sync_actual("OSC")
        self._rebase_active_motion(axis)

    def _rebase_active_motion(self, axis):
        active = self._active_motion
        if not active or active["elapsed"] >= active["duration"]:
            return
        progress = active["elapsed"] / active["duration"]
        remaining = 1.0 - progress
        if remaining:
            active["start"][axis] = round_position(
                (self.session.nominal_xyz_steps[axis] - active["end"][axis] * progress) / remaining)

    def _actual_axis(self, axis, nominal=None):
        s = self.session
        nominal = s.nominal_xyz_steps[axis] if nominal is None else nominal
        state = s.oscillators[axis]
        return nominal + (offset_steps(state.offset_substeps) if state.enabled else 0)

    def _sync_actual(self, source="OSC"):
        s = self.session
        before = tuple(s.xyz)
        s.xyz[:] = [self._actual_axis(i) for i in range(3)]
        for axis, (old, new) in enumerate(zip(before, s.xyz)):
            if old != new:
                for number in (5001 + axis, 5021 + axis, 5041 + axis):
                    record_system_change(s, number, source)

    def advance_oscillators(self, duration_us, nominal_end=None, block=None, skip=False):
        """Advance phase and path; NC motion is paced by its modal feed when enabled."""
        s = self.session
        if duration_us > 0 and block is not None and self.motion_wait_hook:
            start = tuple(s.nominal_xyz_steps)
            end = tuple(nominal_end if nominal_end is not None else start)
            elapsed = 0
            active = {"start": list(start), "end": end,
                      "duration": duration_us, "elapsed": 0}
            self._active_motion = active
            try:
                while active["elapsed"] < duration_us:
                    elapsed = active["elapsed"]
                    chunk = min(10_000, duration_us - elapsed)
                    self.motion_wait_hook(chunk)
                    next_elapsed = elapsed + chunk
                    fraction = next_elapsed / duration_us
                    partial = [round_position(active["start"][i] + (end[i] - active["start"][i]) * fraction)
                               for i in range(3)]
                    had_skip = skip and any(v is not None for v in s.pending_skip)
                    consumed = self._advance_oscillators_once(chunk, partial, block, skip)
                    active["elapsed"] += consumed
                    if self.motion_progress_hook:
                        self.motion_progress_hook()
                    if consumed < chunk or (had_skip and not any(v is not None for v in s.pending_skip)):
                        break
            finally:
                self._active_motion = None
                if self.motion_done_hook:
                    self.motion_done_hook()
            return
        self._advance_oscillators_once(duration_us, nominal_end, block, skip)

    def _advance_oscillators_once(self, duration_us, nominal_end=None, block=None, skip=False):
        """Advance one time slice and append the real polyline at reflections."""
        s = self.session
        if duration_us <= 0:
            if nominal_end is not None:
                s.nominal_xyz_steps[:] = nominal_end
                self._sync_actual("NC")
            return
        start_nominal = tuple(s.nominal_xyz_steps)
        end_nominal = tuple(nominal_end if nominal_end is not None else start_nominal)
        starts = [(a.offset_substeps, a.direction) for a in s.oscillators]
        # The stored stop coordinates are absolute machine positions. Phase is
        # relative to nominal XYZ, so translate the stops at the block start.
        relative_stops = [(a.lower_stop_substeps - start_nominal[i] * 100,
                           a.upper_stop_substeps - start_nominal[i] * 100)
                          for i, a in enumerate(s.oscillators)]
        advances = [advance_phase(a.offset_substeps, a.direction, duration_us,
                                  *relative_stops[i],
                                  a.speed_substeps_per_us) if a.enabled else None
                    for i, a in enumerate(s.oscillators)]
        events = sorted({t for result in advances if result for t, _ in result.reflections})
        times = [0, *events, duration_us]
        points = []
        for elapsed in times:
            t = elapsed / duration_us
            nominal = [round_position(start_nominal[i] + (end_nominal[i] - start_nominal[i]) * t) for i in range(3)]
            actual = []
            for i, axis in enumerate(s.oscillators):
                if axis.enabled:
                    phase = advance_phase(starts[i][0], starts[i][1], elapsed,
                                          *relative_stops[i],
                                          axis.speed_substeps_per_us)
                    value = nominal[i] + offset_steps(phase.offset_substeps)
                    actual.append(max(axis.lower_stop_substeps // 100,
                                      min(axis.upper_stop_substeps // 100, value)))
                else:
                    actual.append(nominal[i])
            pt = tuple(actual)
            if not points or points[-1][1] != pt:
                points.append((elapsed, pt))
        for i, result in enumerate(advances):
            if result:
                s.oscillators[i].offset_substeps = result.offset_substeps
                s.oscillators[i].direction = result.direction
        before_actual = tuple(s.xyz)
        provenance = ("COMBINED" if s.oscillation_active else "NC") if block else "OSC"
        kind = ("skip" if skip else "rapid" if s.motion_mode == 0 else "feed") if block else "oscillation"
        pending = tuple(s.pending_skip)
        skip_target = tuple(points[-1][1][i] if pending[i] is None else pending[i] for i in range(3))
        hit_state = None
        for (ta, a), (tb, b) in zip(points, points[1:]):
            if a == b:
                continue
            hit_t = None
            if skip and any(v is not None for v in pending):
                d = tuple(b[i] - a[i] for i in range(3))
                dimensions = [i for i in range(3) if pending[i] is not None and d[i]]
                t = (skip_target[dimensions[0]] - a[dimensions[0]]) / d[dimensions[0]] if dimensions else 1.0
                # Coordinates are stored at 0.001 mm; permit one step of
                # quantization when the analytical crossing falls between steps.
                if 0 <= t <= 1 and all(abs(a[i] + d[i] * t - skip_target[i]) <= 1 for i in range(3)):
                    hit_t = t
            endpoint = tuple(round(a[i] + (b[i] - a[i]) * hit_t) for i in range(3)) if hit_t is not None else b
            segment = MotionSegment(a, b, kind, block.program_id if block else None,
                                    block.source_line if block else None, s.feed or None,
                                    provenance)
            if hit_t is not None:
                segment = MotionSegment(a, endpoint, kind, block.program_id, block.source_line, s.feed or None, provenance)
            append_or_merge(s.path, segment)
            s.path_revision += 1
            if hit_t is not None:
                hit_state = (int(ta + (tb - ta) * hit_t), endpoint)
                break
        consumed_us = hit_state[0] if hit_state else duration_us
        if hit_state:
            s.nominal_xyz_steps[:] = [round_position(start_nominal[i] + (end_nominal[i] - start_nominal[i]) * consumed_us / duration_us) for i in range(3)]
            for i, axis in enumerate(s.oscillators):
                if axis.enabled:
                    phase = advance_phase(starts[i][0], starts[i][1], consumed_us, *relative_stops[i], axis.speed_substeps_per_us)
                    axis.offset_substeps, axis.direction = phase.offset_substeps, phase.direction
            s.xyz[:] = hit_state[1]
            s.skip_result[:] = hit_state[1]
            s.pending_skip[:] = [None, None, None]
            for axis in range(3): record_system_change(s, 5061 + axis, "NC")
        else:
            s.nominal_xyz_steps[:] = end_nominal
            s.xyz[:] = points[-1][1]
            # If an NC nominal target drives an enabled axis beyond its fixed
            # machine stop, keep the machine at the stop and rebase the hidden
            # nominal coordinate so later idle ticks continue from that place.
            for i, axis in enumerate(s.oscillators):
                if not axis.enabled:
                    continue
                offset = offset_steps(axis.offset_substeps)
                raw = s.nominal_xyz_steps[i] + offset
                lower, upper = axis.lower_stop_substeps // 100, axis.upper_stop_substeps // 100
                if raw < lower or raw > upper:
                    s.xyz[i] = min(upper, max(lower, raw))
                    s.nominal_xyz_steps[i] = s.xyz[i] - offset
                    axis.direction = 1 if raw < lower else -1
            if skip:
                s.skip_result[:] = s.xyz
                for axis in range(3): record_system_change(s, 5061 + axis, "NC")
        for axis, (old, new) in enumerate(zip(before_actual, s.xyz)):
            if old != new:
                source = "NC" if block and end_nominal[axis] != start_nominal[axis] else "OSC"
                for number in (5001 + axis, 5021 + axis, 5041 + axis):
                    record_system_change(s, number, source)
        s.machine_clock.machine_time_us += consumed_us
        s.simulated_time_ms = s.machine_clock.machine_time_us // 1000
        return consumed_us

    def advance_idle(self, duration_us):
        if not self.session.oscillation_active:
            self.session.machine_clock.machine_time_us += duration_us
            self.session.simulated_time_ms = self.session.machine_clock.machine_time_us // 1000
            return
        self.advance_oscillators(duration_us)

    def _dwell(self, duration_us):
        """Hold nominal XYZ while advancing machine time and enabled oscillators."""
        if duration_us <= 0:
            return
        if self.dwell_wait_hook:
            elapsed = 0
            try:
                while elapsed < duration_us:
                    chunk = min(10_000, duration_us - elapsed)
                    self.dwell_wait_hook(chunk)
                    self.advance_idle(chunk)
                    elapsed += chunk
                    if self.motion_progress_hook:
                        self.motion_progress_hook()
            finally:
                if self.motion_done_hook:
                    self.motion_done_hook()
        else:
            self.advance_idle(duration_us)


    def select(self, number):
        if number not in self.programs.programs:
            raise ValueError(f"Program :{number:04d} not found")
        self.session.selected_program = number
        self.session.active_program = number
        self.session.pc = 0
        self.session.executed_blocks = 0
        self.session.stop_reason = ""
        self.session.status = "ready"

    def set(self, number, value):
        if number in (5041, 5042, 5043):
            if not -(2**31) <= int(value) < 2**31:
                raise ValueError("Variable values must fit signed int32")
            axis = number - 5041
            before = self.session.xyz[axis]
            state = self.session.oscillators[axis]
            self.session.nominal_xyz_steps[axis] = int(value) - (offset_steps(state.offset_substeps) if state.enabled else 0)
            self.session.xyz[axis] = int(value)
            from .variables import record_system_change
            record_system_change(self.session, number, "UI")
            if before != self.session.xyz[axis]:
                record_system_change(self.session, 5001 + axis, "derived")
                record_system_change(self.session, 5021 + axis, "derived")
            return
        set_variable(self.session, number, value)

    def value(self, n):
        return variable_value(self.session, n)

    def clear(self):
        from .variables import clear
        clear(self.session)

    def clear_path(self):
        self.session.path.clear()
        self.session.path_revision += 1

    def zero_position(self):
        """Set the simulated XYZ position to the origin without adding motion."""
        for axis in range(3):
            self.set(5041 + axis, 0)

    def run(self, limit=1_000_000):
        self.session.stop_reason = ""
        self.session.status = "running"
        while self.session.status == "running":
            self.step()
            if self.session.status == "paused" and self.session.stop_reason == "":
                self.session.status = "running"
            if self.session.executed_blocks >= limit and self.session.status == "running":
                self.session.status = "limit"
                self.session.stop_reason = "block limit"
        return self.session

    def step(self):
        s = self.session
        if s.executed_blocks >= 1_000_000:
            s.status, s.stop_reason = "limit", "block limit (1,000,000)"
            return
        if s.active_program is None:
            if s.selected_program is None:
                raise ValueError("Select a program first")
            s.active_program, s.pc = s.selected_program, 0
        p = self.programs.programs[s.active_program]
        if s.pc >= len(p.blocks):
            if s.call_stack:
                self._return()
                return
            s.status, s.stop_reason = "completed", "end of program"
            return
        b = p.blocks[s.pc]
        s.source = b
        s.executed_blocks += 1
        s.pc += 1
        w = list(b.words)
        if w and w[0].address == "N":
            w.pop(0)
        words = {x.address: x.raw_value for x in w}
        try:
            previous_words = s.last_words
            next_words = {key: int(read_operand(value, lambda n: variable_value(s, n)))
                            for key, value in words.items() if key.isalpha() and key not in ("G", "H", "M")}
            s.last_words = next_words
            self._execute(b, w, words)
            for address in previous_words.keys() | next_words.keys():
                if previous_words.get(address, 0) != next_words.get(address, 0):
                    record_system_change(s, 4101 + ord(address) - ord("A"), "NC")
        except MotionStopped:
            return
        except (ValueError, OverflowError, SimulationError) as exc:
            s.status = "unsupported" if getattr(exc, "kind", "") == "unsupported" else "error"
            s.stop_reason = f"{type(exc).__name__}: {exc}"
            return
        if s.status == "running":
            s.status = "paused"

    def _execute(self, b, ordered, w):
        s = self.session
        get = lambda n: variable_value(s, n)
        # Modal / motion / distance words are applied before coordinates.
        for x in ordered:
            if x.address == "G":
                g = int(float(x.raw_value))
                if g in (0, 1):
                    before = s.motion_mode
                    s.motion_mode = g
                    if s.motion_mode != before: record_system_change(s, 4001, "NC")
                elif g in (90, 91):
                    before = s.distance_mode
                    s.distance_mode = g
                    if s.distance_mode != before: record_system_change(s, 4003, "NC")
                elif g not in (4, 31, 65, 66, 67): raise SimulationError(f"G{g:02d} unsupported")
                elif g == 67:
                    before = 65 if s.modal_macro else 0
                    s.modal_macro = None
                    if before != 0: record_system_change(s, 4012, "NC")
        if "F" in w: s.feed = read_operand(w["F"], get)
        h = int(w["H"]) if "H" in w else None
        is_macro = any(x.address == "G" and int(float(x.raw_value)) in (65, 66) for x in ordered)
        g_codes = [int(float(x.raw_value)) for x in ordered if x.address == "G"]
        # Axis letters on a G04 block are dwell operands (not destinations).
        if 4 not in g_codes and ("X" in w or "Y" in w or "Z" in w):
            self._move(b, w, 31 in g_codes)
        if 4 in g_codes:
            if "P" in w: dwell_us = max(0, read_operand(w["P"], get) * 1000)
            elif "X" in w: dwell_us = max(0, read_operand(w["X"], get) * 1_000_000)
            else: dwell_us = 0
            if dwell_us:
                self._dwell(dwell_us)
        if h is not None:
            if 1 <= h <= 34:
                self._macro_arithmetic(h, w, get)
            elif 80 <= h <= 86:
                self._branch(h, w, b)
            elif 90 <= h <= 93 and b.program_id in range(9500, 9511):
                record_pattern(s, b, h, ordered)
            elif h == 99:
                alarm = read_operand(w.get("P", "0"), get)
                raise SimulationError(f"P/S alarm {500 + alarm}", "alarm")
            else:
                raise SimulationError(f"G65 H{h:02d} unsupported")
        if 65 in g_codes and h is None and "P" in w:
            self._call(w["P"], w)
        if 66 in g_codes and "P" in w:
            before = 65 if s.modal_macro else 0
            s.modal_macro = (int(w["P"]), self._argument_values(w))
            if before != 65: record_system_change(s, 4012, "NC")
        elif s.modal_macro and 67 not in g_codes and 66 not in g_codes and not (65 in g_codes and h is None):
            self._call(str(s.modal_macro[0]), values=s.modal_macro[1])
        for m in [int(float(x.raw_value)) for x in ordered if x.address == "M"]:
            if m == 98:
                if "P" not in w: raise SimulationError("M98 missing P")
                self._call(w["P"], allow_repeat=True)
            elif m == 99:
                self._return(read_operand(w["P"], get) if "P" in w else None)
            elif m in (2, 30):
                s.parts_count += 1
                record_system_change(s, 3901, "NC")
                s.status, s.stop_reason = "completed", f"M{m:02d}"
            elif m == 0:
                s.status, s.stop_reason = "paused", "M00 program stop"
            elif m in range(8, 20):
                s.events.append(f"M{m:02d} @ {b.program_id}:{b.source_line}")
            else:
                raise SimulationError(f"M{m:02d} unsupported")

    def _move(self, b, w, skip):
        s = self.session
        old = tuple(s.nominal_xyz_steps)
        previous_skip = tuple(s.skip_result)
        target = list(old)
        get = lambda n: variable_value(s, n)
        for i, axis in enumerate("XYZ"):
            if axis in w:
                v = coordinate_operand(w[axis], get)
                target[i] = v if s.distance_mode == 90 else old[i] + v
        end = target.copy()
        kind = "skip" if skip else ("rapid" if s.motion_mode == 0 else "feed")
        pending = s.pending_skip.copy()
        oscillating = s.oscillation_active
        if skip and any(v is not None for v in pending) and not oscillating:
            candidate = [end[i] if pending[i] is None else pending[i] for i in range(3)]
            # Only consume an on-segment coordinate.
            d = [end[i] - old[i] for i in range(3)]
            tvals = [(candidate[i] - old[i]) / d[i] for i in range(3) if d[i] and pending[i] is not None]
            t = tvals[0] if tvals else 1
            if 0 <= t <= 1 and all(abs((old[i] + d[i] * t) - candidate[i]) < 1e-6 for i in range(3)):
                end = candidate
                s.skip_result = end.copy()
                s.pending_skip = [None, None, None]
        elif skip and not oscillating:
            s.skip_result = end.copy()
        if not oscillating and not self.motion_wait_hook:
            actual_old = tuple(s.xyz)
            if tuple(end) != actual_old:
                s.path.append(MotionSegment(actual_old, tuple(end), kind, b.program_id, b.source_line, s.feed or None, "NC"))
                s.path_revision += 1
            s.nominal_xyz_steps[:] = end
            s.xyz[:] = end
            for axis, (before, after) in enumerate(zip(actual_old, end)):
                if before != after:
                    for number in (5001 + axis, 5021 + axis, 5041 + axis): record_system_change(s, number, "NC")
        else:
            if s.feed < 0:
                raise SimulationError("Negative F is unsupported", "invalid_feed")
            distance = sum((end[i] - old[i]) ** 2 for i in range(3)) ** 0.5 / 1000
            feed_mm_min = 6000 if s.motion_mode == 0 and not skip else (s.feed or 2000)
            duration_us = int(distance * 60_000_000 / feed_mm_min) if distance else 0
            self.advance_oscillators(duration_us, end, b, skip)
        for axis, (before, after) in enumerate(zip(previous_skip, s.skip_result)):
            if before != after:
                record_system_change(s, 5061 + axis, "NC")

    def _macro_arithmetic(self, h, w, get):
        if "P" not in w: raise SimulationError(f"H{h:02d} missing P")
        dest = direct_variable(w["P"])
        q = read_operand(w.get("Q", "0"), get)
        r = read_operand(w.get("R", "0"), get)
        if h == 1: out = q + r
        elif h == 2: out = q + r
        elif h == 3: out = q - r
        elif h == 4: out = q * r
        elif h == 5: out = trunc_div(q, r)
        elif h == 11: out = q | r
        elif h == 12: out = q & r
        elif h == 13: out = q ^ r
        elif h == 21: out = int(abs(q) ** 0.5)
        elif h == 22: out = abs(q)
        elif h == 23: out = q - trunc_div(q, r) * r
        elif h in (24, 25):
            if q < 0: raise ValueError("BCD conversion requires non-negative input")
            if h == 24:
                digits = f"{q:X}"
                if any(int(c, 16) > 9 for c in digits): raise ValueError("Invalid BCD digit")
                out = int(digits)
            else: out = int("".join(f"{int(c):X}" for c in str(q)))
        elif h == 26: out = trunc_div(get(dest) * q, r)
        elif h == 27: out = int((q * q + r * r) ** 0.5)
        elif h == 28:
            rad = q * q - r * r
            if rad < 0: raise ValueError("H28 square root domain error")
            out = int(rad ** 0.5)
        elif h in (31, 32, 33):
            import math
            angle = math.radians(r / 1000)
            trig = math.sin(angle) if h == 31 else math.cos(angle) if h == 32 else math.tan(angle)
            out = int(q * trig)
        elif h == 34:
            import math
            out = int(math.degrees(math.atan2(q, r)) * 1000)
        else: raise SimulationError(f"H{h:02d} unsupported")
        if not -(2**31) <= out < 2**31: raise OverflowError("int32 overflow")
        set_variable(self.session, dest, out, "nc")

    def _branch(self, h, w, b):
        s = self.session
        if "P" not in w: raise SimulationError(f"H{h:02d} missing target")
        get = lambda n: variable_value(s, n)
        p = read_operand(w["P"], get)
        q, r = read_operand(w.get("Q", "0"), get), read_operand(w.get("R", "0"), get)
        take = h == 80 or h == 81 and q == r or h == 82 and q != r or h == 83 and q > r or h == 84 and q < r or h == 85 and q >= r or h == 86 and q <= r
        if take:
            program = self.programs.programs[b.program_id]
            if p not in program.label_index: raise SimulationError(f"N{p} label not found", "missing_label")
            s.pc = program.label_index[p]

    def _argument_values(self, words):
        mapping = {"I": 8004, "J": 8005, "K": 8006, "F": 8009, "G": 8010, "H": 8011,
                   "M": 8013, "N": 8014, "P": 8016, "Q": 8017, "R": 8018, "S": 8019,
                   "T": 8020, "X": 8024, "Y": 8025, "Z": 8026}
        values, flags = {}, {}
        get = lambda n: variable_value(self.session, n)
        for address, number in mapping.items():
            if address in words:
                values[number] = read_operand(words[address], get)
                flags[number + 100] = 1
            else:
                flags[number + 100] = 0
        return values, flags

    def _call(self, raw_p, words=None, values=None, allow_repeat=False):
        s = self.session
        argument_numbers = ARGUMENT_VALUE_VARS | ARGUMENT_FLAG_VARS
        previous_arguments = {n: variable_value(s, n) for n in argument_numbers}
        pval = read_operand(raw_p, lambda n: variable_value(s, n))
        txt = str(abs(pval))
        if not allow_repeat or len(txt) <= 4: repeat, target = 1, int(txt)
        else: repeat, target = int(txt[:-4] or "1"), int(txt[-4:])
        if target not in self.programs.programs: raise SimulationError(f"Program :{target:04d} not found", "missing_program")
        if len(s.call_stack) >= 4: raise SimulationError("Call depth exceeds 4", "call_depth")
        if repeat == 0: repeat = 1
        if repeat > 999: raise SimulationError("M98 repeat count exceeds 999", "call_repeat")
        s.call_stack.append(CallFrame(s.active_program, s.pc, target, repeat, s.argument_values.copy(), s.argument_flags.copy()))
        arg_values, arg_flags = values if values is not None else self._argument_values(words or {})
        s.argument_values, s.argument_flags = arg_values.copy(), arg_flags.copy()
        record_derived_changes(s, previous_arguments, "NC")
        s.active_program, s.pc = target, 0

    def _return(self, label=None):
        s = self.session
        if not s.call_stack:
            s.status, s.stop_reason = "completed_top_level_m99", "top-level M99"
            return
        frame = s.call_stack[-1]
        if frame.remaining_repeats > 1 and label is None:
            frame.remaining_repeats -= 1
            s.active_program, s.pc = frame.called_program, 0
            return
        s.call_stack.pop()
        argument_numbers = ARGUMENT_VALUE_VARS | ARGUMENT_FLAG_VARS
        previous_arguments = {n: variable_value(s, n) for n in argument_numbers}
        s.argument_values, s.argument_flags = frame.argument_values, frame.argument_flags
        record_derived_changes(s, previous_arguments, "NC")
        s.active_program, s.pc = frame.caller_program, frame.return_pc
        if label is not None:
            p = self.programs.programs[frame.caller_program]
            n = int(label)
            if n not in p.label_index: raise SimulationError(f"N{n} not found", "missing_label")
            s.pc = p.label_index[n]
