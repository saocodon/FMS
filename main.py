from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from gcode_macro_sim.ui import SimulatorApp


if __name__ == "__main__":
    SimulatorApp().mainloop()
