from .models import ARGUMENT_FLAG_VARS, ARGUMENT_VALUE_VARS, Session, variable_value
from .oscillation import offset_steps


def _linked_variables(number: int) -> tuple[int, ...]:
    if 1000 <= number <= 1015:
        return (1032,)
    if number == 1032:
        return tuple(range(1000, 1016))
    if 1100 <= number <= 1115:
        return (1132 if number < 1108 else 1133,)
    if number in (1132, 1133):
        start = 1100 if number == 1132 else 1108
        return tuple(range(start, start + 8))
    if 5041 <= number <= 5043:
        axis = number - 5041
        return (5001 + axis, 5021 + axis)
    return ()


def record_derived_changes(s: Session, before: dict[int, int], source: str = "derived") -> None:
    for number, previous in before.items():
        if variable_value(s, number) != previous:
            s.discovered_variables.add(number)
            s.variable_sources[number] = source.upper()


def record_system_change(s: Session, number: int, source: str = "NC") -> None:
    s.discovered_variables.add(number)
    s.variable_sources[number] = source.upper()


def set_variable(s: Session, number: int, value: int, source: str = "ui") -> None:
    value = int(value)
    if not -(2**31) <= value < 2**31:
        raise ValueError("Variable values must fit signed int32")
    if source == "nc":
        if (number in ARGUMENT_VALUE_VARS or number in ARGUMENT_FLAG_VARS or 1000 <= number <= 1015 or number in (1032, 5900)
                or number in (5001, 5002, 5003, 5004, 5021, 5022, 5023, 5024, 5041, 5042, 5043, 5044,
                              5061, 5062, 5063, 5064, 5080, 5081, 5082, 5083)):
            raise ValueError(f"#{number} is read-only to NC")
    linked = _linked_variables(number)
    before_linked = {n: variable_value(s, n) for n in linked}
    if 1000 <= number <= 1015:
        if value not in (0, 1): raise ValueError(f"#{number} input must be 0 or 1")
        s.inputs[number - 1000] = int(bool(value))
    elif number == 1032:
        if not 0 <= value <= 0xFFFF: raise ValueError("#1032 packed input must be 0–65535")
        for i in range(16):
            s.inputs[i] = (value >> i) & 1
    elif 1100 <= number <= 1115:
        if value not in (0, 1): raise ValueError(f"#{number} output must be 0 or 1")
        s.outputs[number - 1100] = int(bool(value))
    elif number in (1132, 1133):
        if not 0 <= value <= 255: raise ValueError(f"#{number} packed output must be 0–255")
        start = 0 if number == 1132 else 8
        for i in range(8):
            s.outputs[start + i] = (value >> i) & 1
    elif number == 5900:
        if value not in range(0, 11):
            raise ValueError("#5900 must be 0 or 1–10")
        s.pattern = value
    elif number == 2000:
        raise ValueError("#2000 is fixed at zero")
    elif number in ARGUMENT_VALUE_VARS or number in ARGUMENT_FLAG_VARS:
        raise ValueError(f"#{number} is a read-only macro argument variable")
    elif number in (3901, 3902):
        if number == 3901: s.parts_count = value
        else: s.parts_target = value
    elif 4000 <= number <= 4126 or number in (5001, 5002, 5003, 5004, 5021, 5022, 5023, 5024, 5044, 5064, 5080, 5081, 5082, 5083):
        raise ValueError(f"#{number} is read-only in the simulator")
    elif 1 <= number <= 99 or 2001 <= number <= 2200:
        s.offsets[number] = value
    elif 100 <= number <= 149 or 500 <= number <= 531:
        s.common[number] = value
    elif 5041 <= number <= 5043:
        s.xyz[number - 5041] = value
    elif 5061 <= number <= 5063:
        s.pending_skip[number - 5061] = value
    else:
        raise ValueError(f"Unknown variable #{number}")
    origin = "NC" if source == "nc" else "UI"
    s.discovered_variables.add(number)
    s.variable_sources[number] = origin
    record_derived_changes(s, before_linked, "derived")


def snapshot_values(s: Session) -> dict[int, tuple[int, str]]:
    result = {}
    for n in sorted(s.discovered_variables | s.manual_watch):
        category = variable_category(n)
        origin = s.variable_sources.get(n, "manual watch")
        result[n] = (variable_value(s, n), f"{category} · {origin}")
    return result


def variable_category(n: int) -> str:
    if 1000 <= n <= 1015 or n == 1032: return "input RO"
    if 1100 <= n <= 1115 or n in (1132, 1133): return "output RW"
    if n == 5900: return "pattern RO"
    if n in (3901, 3902): return "parts RW"
    if 1 <= n <= 99 or 2001 <= n <= 2200: return "offset RW"
    if 100 <= n <= 149 or 500 <= n <= 531: return "common RW"
    if n in (5001, 5002, 5003, 5004, 5021, 5022, 5023, 5024, 5041, 5042, 5043, 5044,
             5061, 5062, 5063, 5064, 5080, 5081, 5082, 5083): return "position RO"
    if 4000 <= n <= 4126: return "modal RO"
    if 8000 <= n <= 8046 or 8100 <= n <= 8146: return "argument RO"
    return "system"


def clear(s: Session) -> None:
    selected, manual_watch, path, path_revision = s.selected_program, s.manual_watch, s.path, s.path_revision
    oscillators, clock = s.oscillators, s.machine_clock
    nominal = [-offset_steps(a.offset_substeps) if a.enabled else 0 for a in oscillators]
    fresh = Session(selected_program=selected, manual_watch=manual_watch, path=path,
                    path_revision=path_revision,
                    oscillators=oscillators, machine_clock=clock,
                    oscillation_active=any(a.enabled for a in oscillators),
                    nominal_xyz_steps=nominal, xyz=[0, 0, 0])
    s.__dict__.update(fresh.__dict__)
