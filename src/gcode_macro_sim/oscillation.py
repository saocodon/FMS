"""Deterministic oscillator phase arithmetic (substeps and microseconds)."""
from dataclasses import dataclass
import math

SUBSTEPS_PER_STEP = 100  # 0.00001 mm per phase quantum; public step is 0.001 mm.


def round_half_away(value: int, denominator: int = SUBSTEPS_PER_STEP) -> int:
    """Round signed integer division with ties away from zero."""
    sign = -1 if value < 0 else 1
    q, r = divmod(abs(value), denominator)
    return sign * (q + (2 * r >= denominator))


@dataclass(frozen=True)
class PhaseAdvance:
    offset_substeps: int
    direction: int
    # (elapsed microseconds, reflected offset), excluding the initial point.
    reflections: tuple[tuple[int, int], ...]


def advance_phase(offset: int, direction: int, duration_us: int,
                  lower: int = -20_000_000, upper: int = 20_000_000,
                  speed: int = 5) -> PhaseAdvance:
    """Advance a bounded triangle wave and return every exact stop event."""
    if duration_us < 0 or speed <= 0 or lower >= upper:
        raise ValueError("Invalid oscillator phase interval")
    if not lower <= offset <= upper or direction not in (-1, 1):
        raise ValueError("Invalid oscillator phase state")
    remaining = duration_us
    elapsed = 0
    events = []
    while remaining:
        stop = upper if direction > 0 else lower
        distance = abs(stop - offset)
        wait = (distance + speed - 1) // speed
        if wait > remaining:
            offset += direction * speed * remaining
            elapsed += remaining
            remaining = 0
        else:
            offset = stop
            elapsed += wait
            remaining -= wait
            direction = -direction
            events.append((elapsed, offset))
            # At a stop, the following event requires a positive travel time.
            if wait == 0 and distance == 0:
                continue
    return PhaseAdvance(offset, direction, tuple(events))


def offset_steps(offset_substeps: int) -> int:
    return round_half_away(offset_substeps)


def round_position(value: float) -> int:
    """Round an interpolated public coordinate, with ties away from zero."""
    return math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)
