"""Run Phase 1: parsing and validation."""

import sys

from errors import InputError, QasmError, ValidationError
from parser import parse
from validator import SymbolTable
from Operators import checkOperatorInstruction
from Machine import Machine, exec_initialize, exec_select, exec_macro
from APPLY_imp import ExecApply
from Measure import exec_measure
from copy import copy

def validate_instruction(inst, symbol_table, operators):

    op = inst.inst_type.value

    if op == "IF" or op == "WHILE":

        result_name = inst.condition[0]

        if result_name not in symbol_table.results:
            raise ValidationError(
                f"Result '{result_name}' does not exist.",
                inst.line_number
            )

        def validate_body(instructions):
            path_symbols = copy(symbol_table)
            path_symbols.results = symbol_table.results.copy()
            for body_instruction in instructions:
                if body_instruction.op not in ("APPLY", "MEASURE"):
                    raise ValidationError(
                        "Only APPLY and MEASURE are allowed inside IF/WHILE.",
                        body_instruction.line_number,
                    )
                validate_instruction(body_instruction, path_symbols, operators)
            return path_symbols.results

        if op == "IF":
            then_results = validate_body((inst.then_instruction,))
            else_results = validate_body((inst.else_instruction,))
            symbol_table.results = then_results.intersection(else_results)
        else:
            validate_body(inst.body)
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

        handlers = {
            "INITIALIZE": exec_initialize,
            "SELECT": exec_select,
            "TENSOR": exec_macro,
            "CONCAT": exec_macro,
            "INVERSE": exec_macro,
            "APPLY": ExecApply,
            "MEASURE": exec_measure,
        }

        machine = Machine()
        max_iterations = 1_000

        def condition_matches(condition):
            name, comparison, bits = condition
            equal = machine.results[name] == bits
            return equal if comparison == "==" else not equal

        def execute_simple(instruction):
            handler = handlers.get(instruction.op)
            if handler is None:
                raise QasmError(
                    f"Execution not implemented for {instruction.op}.",
                    instruction.line_number,
                )
            handler(machine, instruction)

        for inst in instructions:
            if inst.op == "IF":
                if condition_matches(inst.condition):
                    execute_simple(inst.then_instruction)
                else:
                    execute_simple(inst.else_instruction)
            elif inst.op == "WHILE":
                iterations = 0
                while condition_matches(inst.condition):
                    if iterations >= max_iterations:
                        raise QasmError("WHILE iteration limit reached.", inst.line_number)
                    for body_instruction in inst.body:
                        execute_simple(body_instruction)
                    iterations += 1
            else:
                execute_simple(inst)


    except QasmError as error:
        print(error, file=sys.stderr)
        return 1

    except Exception as error:
        print(
            f"Internal error: {error}",
            file=sys.stderr
        )
        return 1
    """
    print("Parsing successful.")
    print("Register validation successful.")
    print("Operator validation successful.")
    print("Phase 1 checks passed.")
    """
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
