"""Small reproducible throughput benchmark for the simulator engine."""
from pathlib import Path
import platform
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gcode_macro_sim.parser import parse_text
from gcode_macro_sim.engine import Simulator
from gcode_macro_sim.models import ProgramSet
from gcode_macro_sim.worker import SimulationWorker


def main():
    count = 100_000
    # The run itself discovers ten system variables; add ninety direct targets
    # so the full observed set remains exactly one hundred entries.
    addresses = [*range(1, 51), *range(100, 140)]
    movement_blocks = [
        f"G91G01X1F100H01P#{address}Q{index + 1}R1"
        for index, address in enumerate(addresses)
    ]
    movement_blocks.extend("G91G01X1F100" for _ in range(count - len(movement_blocks)))
    source = ":0001\n" + "\n".join(movement_blocks) + "\nM30\n"
    start = time.perf_counter()
    programs = parse_text(source, "<generated benchmark>")
    parse_seconds = time.perf_counter() - start
    sim = Simulator(programs)
    sim.select(1)
    start = time.perf_counter()
    sim.run(limit=count + 1)
    elapsed = time.perf_counter() - start
    print(f"Python: {platform.python_version()} ({platform.platform()})")
    print(f"CPU: {platform.processor() or 'not reported by OS'}")
    print(f"Input: {count:,} movement blocks; 100 auto-discovered variables; manual watches: 0")
    print(f"Parse: {parse_seconds:.3f}s; execute + retain path: {elapsed:.3f}s")
    reference = 2.425
    print(f"Baseline comparison: previous reference {reference:.3f}s; change {(elapsed / reference - 1) * 100:+.1f}%")
    print(f"Discovered: {len(sim.session.discovered_variables):,}; observed: {len(sim.session.discovered_variables | sim.session.manual_watch):,}")
    print(f"Executed: {sim.session.executed_blocks:,}; segments: {len(sim.session.path):,}; status: {sim.session.status}")
    print(f"Endpoint: {sim.session.xyz[0] / 1000:.3f} mm")

    idle = Simulator(ProgramSet())
    for axis in "XYZ":
        idle.set_oscillator(axis, True)
    start = time.perf_counter()
    idle.advance_idle(60_000_000)
    osc_elapsed = time.perf_counter() - start
    print(f"Oscillators: X/Y/Z idle advance 60 simulated seconds in {osc_elapsed:.6f}s; "
          f"path segments: {len(idle.session.path):,}; endpoint: {tuple(idle.session.xyz)}")

    snapshots = []
    stopped = threading.Event()
    paused = threading.Event()
    axis_disabled = threading.Event()
    def receive(snapshot):
        snapshots.append(time.perf_counter())
        if snapshot["status"] == "stopped": stopped.set()
        if snapshot["status"] == "paused": paused.set()
        if snapshot.get("oscillators", (True,))[2][0] is False: axis_disabled.set()
    worker = SimulationWorker(Simulator(ProgramSet()), receive)
    try:
        for axis in "XYZ": worker.send("SET_OSC_AXIS", axis, True)
        time.sleep(0.35)
        updates = len(snapshots)
        axis_disabled.clear()
        start_toggle = time.perf_counter()
        worker.send("SET_OSC_AXIS", "Z", False)
        toggle_ack = axis_disabled.wait(0.1)
        toggle_ms = (time.perf_counter() - start_toggle) * 1000
        worker.send("SET_OSC_AXIS", "Z", True)
        time.sleep(0.05)
        paused.clear()
        start_pause = time.perf_counter()
        worker.send("PAUSE")
        pause_ack = paused.wait(0.1)
        pause_ms = (time.perf_counter() - start_pause) * 1000
        stopped.clear()
        start_stop = time.perf_counter()
        worker.send("STOP")
        acknowledged = stopped.wait(0.1)
        latency_ms = (time.perf_counter() - start_stop) * 1000
        print(f"Idle worker: {updates} snapshots in 0.35s (target >=4); "
              f"checkbox/Pause/Stop acknowledgements {toggle_ms:.2f}/{pause_ms:.2f}/{latency_ms:.2f}ms "
              f"(target <=100ms each); acknowledged={toggle_ack}/{pause_ack}/{acknowledged}")
    finally:
        worker.send("EXIT")


if __name__ == "__main__":
    main()
