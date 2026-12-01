class QasmError(Exception):
    """Quantum assembler errors"""

    # store the error message and any source line (actual text of the line).
    # errors like empty input have no line number.
    def __init__(
        self,
        message: str,
        line_no: int | None = None,
        *,
        source_line: str | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.line_no = line_no
        self.source_line = source_line

    def __str__(self) -> str:
        if self.line_no is None:
            return f"Error: {self.message}"
        return f"Error on line {self.line_no}: {self.message}"


class InputError(QasmError):
    """input is missing, unreadable, or empty."""


class ParseError(QasmError):
    """An instruction has typo or has the wrong arguments."""


class ValidationError(QasmError):
    """instruction violates a program rule."""


class ResourceLimitError(QasmError):
    """A valid operation exceeds the simulator's resource limits. (limit maybe 200,000 element or whatever limit that makes operations around 1e7~1e8 so they be efficient)"""
