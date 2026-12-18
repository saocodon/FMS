import unittest
import threading
import time
from pathlib import Path

from gcode_macro_sim.engine import Simulator
from gcode_macro_sim.models import Block, Program, ProgramSet, Word
from gcode_macro_sim.oscillation import advance_phase
from gcode_macro_sim.worker import SimulationWorker
from gcode_macro_sim.parser import parse_file


def block(words, line=1, program=1):
    return Block(program, line, "", None,
                 tuple(Word(a, v, i + 1) for i, (a, v) in enumerate(words)), line)


def simulator(blocks):
    p = Program(1, ":0001", "fixture.NC", 1, blocks)
    return Simulator(ProgramSet({1: p}, [p]))


class OscillationTests(unittest.TestCase):
    @staticmethod
    def set_test_stops(sim, lower=-500_000, upper=500_000):
        axis = sim.session.oscillators[0]
        axis.lower_stop_substeps, axis.upper_stop_substeps = lower, upper
        axis.speed_substeps_per_us = 1

    def test_phase_exact_stops_and_large_advance(self):
        for elapsed, expected in ((4_000_000, 20_000_000), (12_000_000, -20_000_000),
                                  (20_000_000, 20_000_000), (24_000_000, 0)):
            state = advance_phase(0, 1, elapsed)
            self.assertEqual(state.offset_substeps, expected)
        result = advance_phase(0, 1, 24_000_000)
        self.assertEqual(result.reflections, ((4_000_000, 20_000_000),
                                              (12_000_000, -20_000_000),
                                              (20_000_000, 20_000_000)))

    def test_independent_axes_and_turn_off_continuity(self):
        sim = simulator([])
        sim.set_oscillator("X", True)
        self.set_test_stops(sim)
        sim.advance_oscillators(200_000)
        sim.set_oscillator("Y", True)
        before = tuple(sim.session.xyz)
        sim.set_oscillator("X", False)
        self.assertEqual(tuple(sim.session.xyz), before)
        self.assertTrue(sim.session.oscillators[1].enabled)
        sim.advance_oscillators(100_000)
        self.assertEqual(sim.session.xyz[0], before[0])
        self.assertNotEqual(sim.session.xyz[1], before[1])

    def test_combined_nc_motion_has_virtual_duration_and_real_endpoint(self):
        blocks = [block([("G", "1"), ("Z", "10000"), ("F", "2000")]), block([("M", "30")], 2)]
        sim = simulator(blocks)
        sim.select(1); sim.step()
        self.assertEqual(tuple(sim.session.xyz), (0, 0, 10000))
        sim = simulator(blocks)
        sim.set_oscillator("X", True)
        sim.select(1)
        sim.step()
        self.assertEqual(tuple(sim.session.xyz), (15000, 0, 10000))
        self.assertEqual(sim.session.machine_clock.machine_time_us, 300_000)
        self.assertEqual(sim.session.path[-1].provenance, "COMBINED")

    def test_nc_motion_contains_mid_block_bounce_vertex(self):
        sim = simulator([block([("G", "1"), ("Z", "60000"), ("F", "2000")])])
        sim.set_oscillator("X", True)
        self.set_test_stops(sim)
        sim.select(1); sim.step()
        self.assertEqual(sim.session.machine_clock.machine_time_us, 1_800_000)
        self.assertTrue(any(seg.to_xyz_steps[0] == 5000 for seg in sim.session.path))
        self.assertTrue(any(seg.to_xyz_steps[0] == -5000 for seg in sim.session.path))

    def test_reflection_vertex_and_idle_path_coalescing(self):
        sim = simulator([])
        sim.set_oscillator("X", True)
        self.set_test_stops(sim)
        sim.advance_idle(500_000)
        self.assertEqual(sim.session.xyz[0], 5000)
        self.assertEqual(sim.session.variable_sources[5041], "OSC")
        self.assertEqual(sim.session.path[-1].to_xyz_steps[0], 5000)
        count = len(sim.session.path)
        sim.advance_idle(100_000)
        self.assertEqual(len(sim.session.path), count + 1)  # new direction begins at the stop
        sim.advance_idle(100_000)
        self.assertEqual(len(sim.session.path), count + 1)  # collinear redraw tick coalesces

    def test_g31_stops_at_first_actual_path_hit(self):
        sim = simulator([block([("G", "31"), ("Z", "10000"), ("F", "2000")]),
                         block([("M", "30")], 2)])
        sim.set_oscillator("X", True)
        sim.set(5061, 1000)
        sim.set(5063, 667)
        sim.select(1)
        sim.step()
        self.assertEqual(tuple(sim.session.xyz), (1000, 0, 667))
        self.assertEqual(tuple(sim.session.skip_result), (1000, 0, 667))
        self.assertEqual(sim.session.path[-1].to_xyz_steps, (1000, 0, 667))
        self.assertLess(sim.session.machine_clock.machine_time_us, 300_000)

    def test_dwell_advances_phase_and_clear_set_preserve_machine_state(self):
        sim = simulator([block([("G", "4"), ("P", "500")])])
        sim.set_oscillator("X", True)
        self.set_test_stops(sim)
        sim.select(1)
        sim.step()
        self.assertEqual(sim.session.xyz[0], 5000)
        sim.set(5041, 2000)
        self.assertEqual(sim.session.xyz[0], 2000)
        sim.zero_position()
        self.assertEqual(sim.session.xyz[0], 0)
        sim.clear()
        self.assertEqual(sim.session.xyz[0], 0)
        self.assertTrue(sim.session.oscillators[0].enabled)
        self.assertTrue(sim.session.oscillation_active)
        self.assertEqual(sim.session.machine_clock.machine_time_us, 500_000)

    def test_g04_x_word_is_dwell_not_axis_destination(self):
        sim = simulator([block([("G", "4"), ("X", "1")])])
        sim.select(1)
        sim.step()
        self.assertEqual(tuple(sim.session.xyz), (0, 0, 0))
        self.assertEqual(sim.session.machine_clock.machine_time_us, 1_000_000)

    def test_worker_honors_g04_dwell_and_keeps_oscillator_moving(self):
        p = Program(1, ":0001", "dwell.NC", 1,
                    [block([("G", "4"), ("P", "200")]),
                     block([("M", "30")], 2)])
        snapshots = []
        completed = threading.Event()

        def on_snapshot(snapshot):
            snapshots.append(snapshot)
            if snapshot["status"] == "completed":
                completed.set()

        sim = Simulator(ProgramSet({1: p}, [p]))
        worker = SimulationWorker(sim, on_snapshot)
        try:
            worker.send("SET_OSC_AXIS", "X", True)
            worker.send("SELECT", 1)
            worker.send("RUN")
            started = time.monotonic()
            self.assertTrue(completed.wait(1.0), "G04 P200 did not complete after dwelling")
            elapsed = time.monotonic() - started
            self.assertGreaterEqual(elapsed, 0.16)
            self.assertLess(elapsed, 0.8)
            self.assertAlmostEqual(sim.session.machine_clock.machine_time_us, 200_000, delta=10_000)
            self.assertAlmostEqual(sim.session.xyz[0], 10_000, delta=500)
            self.assertGreaterEqual(sum(1 for snap in snapshots if snap["xyz"][0] > 0), 2)
        finally:
            worker.send("EXIT")

    def test_absolute_stops_and_toggle_preserve_reversal_direction(self):
        sim = simulator([])
        sim.set(5041, 150_000)  # machine coordinate X=150 mm
        sim.set_oscillator("X", True)
        sim.advance_oscillators(1_000_000)
        self.assertEqual(sim.session.xyz[0], 200_000)
        self.assertEqual(sim.session.oscillators[0].direction, -1)
        sim.set_oscillator("X", False)
        self.assertEqual(sim.session.xyz[0], 200_000)
        sim.set_oscillator("X", True)
        self.assertEqual(sim.session.oscillators[0].direction, -1)
        sim.advance_oscillators(100_000)
        self.assertEqual(sim.session.xyz[0], 195_000)

    def test_nc_cannot_leave_enabled_axis_absolute_stop_and_idle_recovers(self):
        sim = simulator([block([("G", "1"), ("X", "250000"), ("F", "2000")])])
        sim.set_oscillator("X", True)
        sim.select(1); sim.step()
        self.assertLessEqual(sim.session.xyz[0], 200_000)
        self.assertTrue(any(seg.to_xyz_steps[0] == 200_000 for seg in sim.session.path))
        self.assertEqual(sim.session.oscillators[0].direction, -1)
        sim.advance_idle(1_000_000)
        self.assertLess(sim.session.xyz[0], 200_000)

    def test_worker_ticks_without_nc_and_load_preserves_oscillator(self):
        sim = simulator([])
        updates = []
        changed = threading.Event()

        def on_snapshot(snapshot):
            updates.append(snapshot)
            if snapshot["xyz"][0] > 0:
                changed.set()

        worker = SimulationWorker(sim, on_snapshot)
        try:
            worker.send("SET_OSC_AXIS", "X", True)
            self.assertTrue(changed.wait(1.0), "idle oscillator did not move without an NC program")
            update_start = len(updates)
            time.sleep(0.32)
            self.assertGreaterEqual(len(updates) - update_start, 3, "oscillator snapshots fell below 10 Hz")
            before = sim.session.xyz[0]
            p = Program(7, ":0007", "other.NC", 1, [])
            worker.send("LOAD_PROGRAMS", ProgramSet({7: p}, [p]))
            time.sleep(0.05)
            self.assertTrue(sim.session.oscillators[0].enabled)
            self.assertGreaterEqual(sim.session.xyz[0], before)
            self.assertGreaterEqual(len(updates), 2)
        finally:
            worker.send("EXIT")

    def test_worker_interpolates_feed_motion_in_real_time(self):
        p = Program(1, ":0001", "feed.NC", 1,
                    [block([("G", "1"), ("X", "10000"), ("F", "2000")]),
                     block([("M", "30")], 2)])
        snapshots = []
        moved = threading.Event()
        completed = threading.Event()

        def on_snapshot(snapshot):
            snapshots.append(snapshot)
            if 0 < snapshot["xyz"][0] < 10_000:
                moved.set()
            if snapshot["status"] == "completed":
                completed.set()

        sim = Simulator(ProgramSet({1: p}, [p]))
        worker = SimulationWorker(sim, on_snapshot)
        try:
            worker.send("SELECT", 1)
            worker.send("RUN")
            start = time.monotonic()
            self.assertTrue(moved.wait(1.0), "feed move jumped directly to its endpoint")
            self.assertTrue(completed.wait(2.0), "F2000 move did not complete in real time")
            elapsed = time.monotonic() - start
            self.assertGreaterEqual(elapsed, 0.25)
            self.assertLess(elapsed, 1.0)
            self.assertEqual(tuple(sim.session.xyz), (10_000, 0, 0))
            self.assertGreaterEqual(sum(1 for snap in snapshots
                                        if 0 < snap["xyz"][0] < 10_000), 2)
        finally:
            worker.send("EXIT")

    def test_modal_feed_controls_real_time_duration(self):
        elapsed_by_feed = {}
        for feed in (2000, 4000):
            p = Program(1, ":0001", "feed.NC", 1,
                        [block([("G", "1"), ("X", "10000"), ("F", str(feed))]),
                         block([("M", "30")], 2)])
            completed = threading.Event()
            sim = Simulator(ProgramSet({1: p}, [p]))
            worker = SimulationWorker(sim, lambda snap: completed.set()
                                      if snap["status"] == "completed" else None)
            try:
                worker.send("SELECT", 1)
                worker.send("RUN")
                started = time.monotonic()
                self.assertTrue(completed.wait(2.0), f"F{feed} motion timed out")
                elapsed_by_feed[feed] = time.monotonic() - started
            finally:
                worker.send("EXIT")
        self.assertGreater(elapsed_by_feed[2000], elapsed_by_feed[4000] * 1.5)
        self.assertAlmostEqual(elapsed_by_feed[2000], 0.3, delta=0.12)
        self.assertAlmostEqual(elapsed_by_feed[4000], 0.15, delta=0.10)

    def test_stop_interrupts_long_feed_block_at_current_position(self):
        p = Program(1, ":0001", "stop.NC", 1,
                    [block([("G", "1"), ("X", "100000"), ("F", "2000")]),
                     block([("M", "30")], 2)])
        moved = threading.Event()
        stopped = threading.Event()

        def on_snapshot(snapshot):
            if 0 < snapshot["xyz"][0] < 100_000:
                moved.set()
            if snapshot["status"] == "stopped":
                stopped.set()

        sim = Simulator(ProgramSet({1: p}, [p]))
        worker = SimulationWorker(sim, on_snapshot)
        try:
            worker.send("SELECT", 1)
            worker.send("RUN")
            self.assertTrue(moved.wait(1.0))
            worker.send("STOP")
            self.assertTrue(stopped.wait(0.5), "stop waited for the entire feed move")
            self.assertGreater(sim.session.xyz[0], 0)
            self.assertLess(sim.session.xyz[0], 100_000)
        finally:
            worker.send("EXIT")

    def test_pause_and_resume_are_serviced_inside_feed_block(self):
        p = Program(1, ":0001", "pause.NC", 1,
                    [block([("G", "1"), ("X", "100000"), ("F", "2000")]),
                     block([("M", "30")], 2)])
        snapshots = []
        moved = threading.Event()
        paused = threading.Event()
        completed = threading.Event()

        def on_snapshot(snapshot):
            snapshots.append(snapshot)
            if snapshot["xyz"][0] >= 1_000:
                moved.set()
            if snapshot["status"] == "paused":
                paused.set()
            if snapshot["status"] == "completed":
                completed.set()

        sim = Simulator(ProgramSet({1: p}, [p]))
        worker = SimulationWorker(sim, on_snapshot)
        try:
            worker.send("SELECT", 1)
            worker.send("RUN")
            self.assertTrue(moved.wait(1.0))
            worker.send("PAUSE")
            self.assertTrue(paused.wait(1.0), "pause waited for the whole NC block")
            held = sim.session.xyz[0]
            time.sleep(0.08)
            self.assertEqual(sim.session.xyz[0], held)
            worker.send("RUN")
            self.assertTrue(completed.wait(4.0), "resumed feed block did not finish")
            self.assertEqual(sim.session.xyz[0], 100_000)
        finally:
            worker.send("EXIT")

    def test_pause_stop_and_clear_canvas_do_not_stop_idle_motion(self):
        sim = simulator([])
        snapshots = []
        worker = SimulationWorker(sim, snapshots.append)
        try:
            worker.send("SET_OSC_AXIS", "X", True)
            time.sleep(0.1)
            worker.send("PAUSE")
            phase_after_pause = sim.session.oscillators[0].offset_substeps
            time.sleep(0.08)
            self.assertNotEqual(sim.session.oscillators[0].offset_substeps, phase_after_pause)
            worker.send("STOP")
            phase_after_stop = sim.session.oscillators[0].offset_substeps
            time.sleep(0.08)
            self.assertNotEqual(sim.session.oscillators[0].offset_substeps, phase_after_stop)
            worker.send("CLEAR_PATH")
            deadline = time.monotonic() + 1
            while not sim.session.path and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(sim.session.path)
            self.assertNotEqual(sim.session.path[-1].from_xyz_steps, sim.session.path[-1].to_xyz_steps)
        finally:
            worker.send("EXIT")

    def test_root_nc_program_0003_with_oscillation_on_and_off(self):
        root = Path(__file__).resolve().parents[1]
        programs = parse_file(root / "All program may mai FS- OA.NC")
        for enabled, expected in ((False, (0, 0, 10000)), (True, (15000, 0, 10000))):
            sim = Simulator(programs)
            sim.set(29, 10000)
            sim.set_oscillator("X", enabled)
            sim.select(3)
            sim.run()
            self.assertEqual(sim.session.status, "completed")
            self.assertEqual(tuple(sim.session.xyz), expected)
            self.assertEqual(sim.value(29), 10000)


if __name__ == "__main__":
    unittest.main()
