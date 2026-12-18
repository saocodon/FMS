# Macro A Simulator

Offline desktop simulator for the Macro A subset documented in `docs/`. It opens one or more `.NC` files, indexes programs separately, runs blocks and subprogram calls, watches and sets supported variables, and draws the executed XYZ tool path.

## Launch

From the project root in PowerShell:

```powershell
./launch.ps1
```

The launcher uses `.venv` when its Tk runtime works and falls back to the installed Tk-enabled Python runtime otherwise. The root sample `All program may mai FS- OA.NC` opens automatically. Use **OPEN NC…** to load other files. Select a program, then choose **RUN** or **STEP**. Assigned variables and system variables changed by simulation appear automatically in Variable Watch; **WATCH +** can show a variable before it changes.

The **X**, **Y**, and **Z** checkboxes in Tool Path run independent oscillators, including when NC is idle or before a file is opened. Each axis moves between absolute machine coordinates −200 mm and +200 mm at 50 mm/s. All three projections use this same ±200 mm frame so the stop faces align with the canvas edges. These are simulator settings, not real machine travel limits. During NC movement the drawn path combines NC motion and oscillation, and TOOL XYZ plus position variables show actual XYZ. The checkboxes start off each time the app opens. Turning an axis off keeps the current tool position; turning it back on preserves the last reversal direction.

NC motion plays in real time. G01/G31 use the active modal **F** in mm/min (for example, F2000 moves at 33.33 mm/s); the simulator uses 2000 mm/min until a feed is set. G00 uses a 6000 mm/min rapid rate. Position and path update while the move is in progress, and Pause/Stop take effect within a movement tick. G04 dwell remains simulated without waiting in real time.

The tool path accumulates across program selections and runs. **ZERO XYZ** places the simulated tool at the origin without drawing a jump; **CLEAR CANVAS** clears only path history; **CLEAR ALL VARS** resets variables and actual position while retaining the path and oscillator state. Setting #5041–#5043 also places the actual tool position without drawing a jump. Variable values remain integer steps (0.001 mm under the metric IS-B assumption).

Unknown machine-specific codes stop at the current source line. M08/M09/M10–M19 are recorded as auxiliary events; there is no PLC or machine feedback simulation.

## Verification

See the [implementation quickstart](specs/001-gcode-macro-simulator/quickstart.md) and [recorded results](specs/001-gcode-macro-simulator/simulation-results.md) for scenarios and measured outcomes. Run the deterministic tests with:

```powershell
./.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Run the scale and oscillator benchmark with:

```powershell
./.venv/Scripts/python.exe tests/benchmark.py
```
