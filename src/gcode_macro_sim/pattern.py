def decode_digits(value: str) -> str:
    digits = "".join(c for c in value if c.isdigit())
    if len(digits) < 3:
        return ""
    chars = [digits[i:i + 3] for i in range(0, len(digits) - 2, 3)]
    return "".join(chr(int(c)) for c in chars if 32 <= int(c) <= 126).strip()


def record_pattern(s, block, h, words):
    row = s.pattern_metadata.setdefault(block.program_id, {"source": block.source_line, "records": []})
    row["records"].append({"h": h, **{w.address: w.raw_value for w in words}})
