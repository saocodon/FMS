import re
from pathlib import Path

from .models import Block, Program, ProgramSet, Word

_WORD = re.compile(r"([A-Z])([+-]?(?:#\d+|\d+\.?\d*|\.\d+))", re.I)


def parse_text(text: str, source_file: str = "<memory>") -> ProgramSet:
    result = ProgramSet()
    current = None
    for line_no, original in enumerate(text.splitlines(), 1):
        line = original.split(";", 1)[0]
        line = re.sub(r"\([^)]*\)", "", line).strip()
        if not line or line == "%" or line.upper().startswith("&HE:"):
            continue
        header = re.match(r"^([:O])(\d+)\s*$", line, re.I)
        if header:
            number = int(header.group(2))
            if number in result.programs:
                raise ValueError(f"Duplicate program {number} at {source_file}:{line_no}")
            current = Program(number, f"{header.group(1)}{header.group(2)}", source_file, line_no)
            result.programs[number] = current
            result.ordered.append(current)
            continue
        if current is None:
            continue
        matches = list(_WORD.finditer(line))
        residue = list(line)
        for match in matches:
            for pos in range(match.start(), match.end()): residue[pos] = " "
        if "".join(residue).strip():
            column = next(i + 1 for i, char in enumerate(residue) if not char.isspace())
            raise ValueError(f"Unsupported character at {source_file}:{line_no}:{column}")
        words = tuple(Word(m.group(1).upper(), m.group(2), m.start() + 1) for m in matches)
        if not words:
            continue
        label = None
        if words[0].address == "N" and words[0].raw_value.isdigit():
            label = int(words[0].raw_value)
            if label in current.label_index:
                raise ValueError(f"Duplicate N label {label} in {current.display_id} at line {line_no}")
        block = Block(current.number, line_no, original.rstrip(), label, words, len(current.blocks))
        if label is not None:
            current.label_index[label] = block.ordinal
        current.blocks.append(block)
    if not result.programs:
        raise ValueError(f"No program headers found in {source_file}")
    return result


def parse_file(path: str | Path) -> ProgramSet:
    path = Path(path)
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return parse_text(raw.decode(encoding), str(path.resolve()))
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Cannot decode {path}")
