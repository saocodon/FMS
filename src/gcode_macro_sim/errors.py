from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorRecord:
    kind: str
    message: str
    program: int | None = None
    file: str = ""
    line: int = 0
    block_text: str = ""

    def render(self) -> str:
        p = f":{self.program:04d} " if self.program is not None else ""
        return f"{p}{self.file}:{self.line}: {self.message}"
