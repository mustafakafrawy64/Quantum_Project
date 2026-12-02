
"""Run Phase 1: parsing and validation."""

import sys

from errors import InputError, QasmError, ValidationError
from parser import parse
from validator import SymbolTable
from Operators import checkOperatorInstruction


def validate_instruction(inst, symbol_table, operators):

    op = inst.inst_type.value

    if op == "IF" or op == "WHILE":

        result_name = inst.condition[0]

        if result_name not in symbol_table.results:
            raise ValidationError(
                f"Result '{result_name}' does not exist.",
                inst.line_number
            )

        if op == "IF":
            validate_instruction(
                inst.then_instruction,
                symbol_table,
                operators
            )

            validate_instruction(
                inst.else_instruction,
                symbol_table,
                operators
            )

        else:
            for body_instruction in inst.body:
                validate_instruction(
                    body_instruction,
                    symbol_table,
                    operators
                )

        return

    symbol_table.inst_validation(inst)

    if op == "APPLY":
        register = inst.args[1]
        register_size = symbol_table.get_size(register)

        checkOperatorInstruction(
            inst,
            operators,
            register_size
        )

    elif op in ("TENSOR", "CONCAT", "INVERSE"):
        checkOperatorInstruction(
            inst,
            operators
        )


def main():

    try:
        source = sys.stdin.read()

        if not source.strip():
            raise InputError("No instructions found.")

        instructions = parse(source)

        if not instructions:
            raise InputError("No instructions found.")

        symbol_table = SymbolTable()
        operators = {}

        for inst in instructions:
            validate_instruction(
                inst,
                symbol_table,
                operators
            )

    except QasmError as error:
        print(error, file=sys.stderr)
        return 1

    except Exception as error:
        print(
            f"Internal error: {error}",
            file=sys.stderr
        )
        return 1

    print("Parsing successful.")
    print("Register validation successful.")
    print("Operator validation successful.")
    print("Phase 1 checks passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
