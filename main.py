"""Read and check a quantum assembly program from standard input."""

import sys

from errors import InputError, QasmError
from parser import parse
from validator import SymbolTable


def main() -> int:
    try:
        instructions = parse(sys.stdin.read())
        if not instructions:
            raise InputError("No instructions found")
        SymbolTable().validate_program(instructions)
    except QasmError as error:
        print(error, file=sys.stderr)
        return 1
    except Exception:
        print("Internal error: the runner could not finish checking the program.", file=sys.stderr)
        return 1

    print("Syntax and register checks passed. Gate validation and simulation are not connected.")
    # output? measure is output?
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
