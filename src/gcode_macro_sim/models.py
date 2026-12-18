from dataclasses import dataclass, field

ARGUMENT_VALUE_VARS = frozenset((8004, 8005, 8006, 8009, 8010, 8011, 8013, 8014, 8016, 8017,
                                 8018, 8019, 8020, 8024, 8025, 8026, 8030, 8031, 8032, 8033,
                                 8035, 8036, 8037, 8038, 8039, 8040, 8041, 8042, 8045, 8046))
ARGUMENT_FLAG_VARS = frozenset(n + 100 for n in ARGUMENT_VALUE_VARS)


@dataclass(frozen=True)
class Word:
    address: str
    raw_value: str
    column: int


@dataclass(frozen=True)
class Block:
    program_id: int
    source_line: int
    source_text: str
    label: int | None
    words: tuple[Word, ...]
    ordinal: int


@dataclass
class Program:
    number: int
    display_id: str
    source_file: str
    start_line: int
    blocks: list[Block] = field(default_factory=list)
    label_index: dict[int, int] = field(default_factory=dict)


@dataclass
class ProgramSet:
    programs: dict[int, Program] = field(default_factory=dict)
    ordered: list[Program] = field(default_factory=list)


@dataclass(frozen=True)
class MotionSegment:
    from_xyz_steps: tuple[int, int, int]
    to_xyz_steps: tuple[int, int, int]
    motion_kind: str
    source_program: int | None
    source_line: int | None
    feed: int | None = None
    provenance: str = "NC"


@dataclass
class OscillatorAxis:
    enabled: bool = False
    offset_substeps: int = 0
    direction: int = 1
    # Absolute machine coordinates: ±200 mm, represented in 0.00001 mm quanta.
    lower_stop_substeps: int = -20_000_000
    upper_stop_substeps: int = 20_000_000
    speed_substeps_per_us: int = 5  # 50 mm/s at 0.00001 mm per substep


@dataclass
class MachineClock:
    machine_time_us: int = 0


@dataclass
class CallFrame:
    caller_program: int
    return_pc: int
    called_program: int
    remaining_repeats: int
    argument_values: dict[int, int] = field(default_factory=dict)
    argument_flags: dict[int, int] = field(default_factory=dict)


@dataclass
class Session:
    selected_program: int | None = None
    active_program: int | None = None
    pc: int = 0
    status: str = "ready"
    call_stack: list[CallFrame] = field(default_factory=list)
    xyz: list[int] = field(default_factory=lambda: [0, 0, 0])
    nominal_xyz_steps: list[int] = field(default_factory=lambda: [0, 0, 0])
    oscillators: list[OscillatorAxis] = field(default_factory=lambda: [OscillatorAxis() for _ in range(3)])
    oscillation_active: bool = False
    machine_clock: MachineClock = field(default_factory=MachineClock)
    osc_idle_segment_index: int | None = None
    common: dict[int, int] = field(default_factory=dict)
    offsets: dict[int, int] = field(default_factory=dict)
    inputs: list[int] = field(default_factory=lambda: [0] * 16)
    outputs: list[int] = field(default_factory=lambda: [0] * 16)
    pattern: int = 0
    distance_mode: int = 90
    motion_mode: int = 0
    feed: int = 0
    path: list[MotionSegment] = field(default_factory=list)
    path_revision: int = 0
    executed_blocks: int = 0
    simulated_time_ms: int = 0
    manual_watch: set[int] = field(default_factory=set)
    discovered_variables: set[int] = field(default_factory=set)
    source: Block | None = None
    stop_reason: str = ""
    pending_skip: list[int | None] = field(default_factory=lambda: [None, None, None])
    skip_result: list[int] = field(default_factory=lambda: [0, 0, 0])
    events: list[str] = field(default_factory=list)
    pattern_metadata: dict = field(default_factory=dict)
    modal_macro: tuple[int, dict] | None = None
    argument_values: dict[int, int] = field(default_factory=dict)
    argument_flags: dict[int, int] = field(default_factory=dict)
    parts_count: int = 0
    parts_target: int = 0
    last_words: dict[str, int] = field(default_factory=dict)
    variable_sources: dict[int, str] = field(default_factory=dict)


def variable_value(session: Session, number: int) -> int:
    if number in ARGUMENT_VALUE_VARS:
        return session.argument_values.get(number, 0)
    if number in ARGUMENT_FLAG_VARS:
        return session.argument_flags.get(number, 0)
    if 1000 <= number <= 1015:
        return session.inputs[number - 1000]
    if number == 1032:
        return sum(bit << i for i, bit in enumerate(session.inputs))
    if 1100 <= number <= 1115:
        return session.outputs[number - 1100]
    if number == 1132:
        return sum(bit << i for i, bit in enumerate(session.outputs[:8]))
    if number == 1133:
        return sum(bit << i for i, bit in enumerate(session.outputs[8:]))
    if number == 5900:
        return session.pattern
    if number == 2000:
        return 0
    if number == 3901: return session.parts_count
    if number == 3902: return session.parts_target
    if number == 4001: return session.motion_mode
    if number == 4003: return session.distance_mode
    if number == 4012: return 65 if session.modal_macro else 0
    if 4000 <= number <= 4022: return 0
    if 4101 <= number <= 4126:
        address = chr(ord("A") + number - 4101)
        return session.last_words.get(address, 0)
    if 1 <= number <= 99 or 2001 <= number <= 2200:
        return session.offsets.get(number, 0)
    if 100 <= number <= 149 or 500 <= number <= 531:
        return session.common.get(number, 0)
    if number in (5001, 5002, 5003):
        return session.xyz[number - 5001]
    if number == 5004:
        return 0
    if number in (5021, 5022, 5023):
        return session.xyz[number - 5021]
    if number == 5024:
        return 0
    if number in (5041, 5042, 5043):
        return session.xyz[number - 5041]
    if number == 5044:
        return 0
    if number in (5061, 5062, 5063):
        return session.skip_result[number - 5061]
    if number == 5064:
        return 0
    if number in (5080, 5081, 5082, 5083):
        return 0
    raise ValueError(f"Unknown variable #{number}")
