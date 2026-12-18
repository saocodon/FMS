import re
from decimal import Decimal, ROUND_DOWN


def trunc_div(a: int, b: int) -> int:
    if b == 0:
        raise ValueError("Division by zero")
    return int(a / b)


def read_operand(raw: str, getvar) -> int:
    if raw.startswith("#"):
        n = int(raw[1:])
        if 900 <= n <= 999:
            n = getvar(1000 + int(str(n)[-1]))
        return getvar(n)
    if raw.startswith("-#"):
        return -read_operand(raw[1:], getvar)
    return int(Decimal(raw))


def coordinate_operand(raw: str, getvar) -> int:
    if raw.startswith("#") or raw.startswith("-#"):
        return read_operand(raw, getvar)
    value = Decimal(raw)
    return int((value * (1000 if "." in raw else 1)).to_integral_value(rounding=ROUND_DOWN))


def direct_variable(raw: str) -> int:
    m = re.fullmatch(r"#(\d+)", raw)
    if not m:
        raise ValueError(f"Expected variable address, got {raw}")
    return int(m.group(1))
