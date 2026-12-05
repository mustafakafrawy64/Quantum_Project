import sys
import re
from enum import Enum
from errors import QasmError, ParseError


def fix_angles(line):
    return re.sub(
        r"\(([^)]*)\)",
        lambda m: "(" + re.sub(r"\s*([*/+-])\s*", r"\1", m.group(1).strip()) + ")",
        line
    )


class InstType(Enum):
    INITIALIZE = "INITIALIZE"
    SELECT = "SELECT"
    APPLY = "APPLY"
    MEASURE = "MEASURE"
    CONCAT = "CONCAT"
    TENSOR = "TENSOR"
    INVERSE = "INVERSE"
    IF = "IF"
    WHILE = "WHILE"


class Instruction:
    def __init__(
        self,
        inst_type,
        args,
        line_number,
        target=None,
        condition=None,
        then_instruction=None,
        else_instruction=None,
        body=None
    ):
        self.inst_type = InstType(inst_type.upper())
        self.args = args
        self.line_number = line_number
        self.target = target
        self.condition = condition
        self.then_instruction = then_instruction
        self.else_instruction = else_instruction
        self.body = body if body is not None else []

        self.op = self.inst_type.value
        self.line_no = line_number

    def __repr__(self):
        if self.inst_type == InstType.IF:
            return (
                f"Line {self.line_number}: IF {self.condition} "
                f"THEN {self.then_instruction} "
                f"ELSE {self.else_instruction}"
            )
        if self.inst_type == InstType.WHILE:
            return (
                f"Line {self.line_number}: WHILE {self.condition} "
                f"BODY {self.body}"
            )
        if self.target is not None:
            return (
                f"Line {self.line_number}: "
                f"{self.target} {self.inst_type.value} {self.args}"
            )
        return (
            f"Line {self.line_number}: "
            f"{self.inst_type.value} {self.args}"
        )


def parse_condition(condition, line_number, source_line):
    condition = condition.strip()

    match = re.fullmatch(
        r"\(\s*([A-Z_][A-Z0-9_]*)\s*(==|!=)\s*\[([01]+)\]\s*\)",
        condition
    )
    if not match:
        raise ParseError(
            "Invalid condition. Expected (RES == [10]) or (RES != [10]).",
            line_number,
            source_line=source_line
        )
    result_name, operator, bits = match.groups()
    return result_name, operator, bits


def parse_simple_instruction(line, line_number):
    original_line = line
    line = fix_angles(line.strip())
    words = line.split()
    if not words:
        raise ParseError(
            "Empty instruction.",
            line_number,
            source_line=original_line
        )
    if words[0] in ("IF", "WHILE") or words[0] == "}":
        raise ParseError(
            "Nested or misplaced control instructions are not supported.",
            line_number,
            source_line=original_line
        )
    for word in words:
        if word.startswith("R(") and (
            not word.endswith(")") or word == "R()"
        ):
            raise ParseError(
                f"Invalid angle gate '{word}'. Use R(pi/4).",
                line_number,
                source_line=original_line
            )
    command = words[0]
    if command in ("INITIALIZE", "INITIALIZER"):
        if len(words) == 2:
            return Instruction("INITIALIZE", [words[1]], line_number)
        if len(words) == 3:
            value = words[2]
            if value.startswith("[") or value.endswith("]"):
                if not (
                    value.startswith("[")
                    and value.endswith("]")
                ):
                    raise ParseError(
                        "Invalid bit string in INITIALIZE.",
                        line_number,
                        source_line=original_line
                    )
                bits = value[1:-1]
                if not bits or not set(bits) <= {"0", "1"}:
                    raise ParseError(
                        "Invalid bit string in INITIALIZE.",
                        line_number,
                        source_line=original_line
                    )
                return Instruction(
                    "INITIALIZE",
                    [words[1], bits],
                    line_number
                )

            try:
                size = int(value)
            except ValueError:
                raise ParseError(
                    "Invalid size in INITIALIZE.",
                    line_number,
                    source_line=original_line
                )
            return Instruction(
                "INITIALIZE",
                [words[1], size],
                line_number
            )
        raise ParseError(
            "Invalid number of arguments for INITIALIZE.",
            line_number,
            source_line=original_line
        )
    if command == "SELECT":
        if len(words) != 5:
            raise ParseError(
                "SELECT needs 4 arguments.",
                line_number,
                source_line=original_line
            )
        try:
            args = [
                words[1],
                words[2],
                int(words[3]),
                int(words[4])
            ]
        except ValueError:
            raise ParseError(
                "Invalid argument types for SELECT.",
                line_number,
                source_line=original_line
            )
        return Instruction("SELECT", args, line_number)
    if command == "APPLY":
        if len(words) != 3:
            raise ParseError(
                "APPLY needs 2 arguments.",
                line_number,
                source_line=original_line
            )
        return Instruction("APPLY", words[1:], line_number)
    if command == "MEASURE":
        if len(words) != 3:
            raise ParseError(
                "MEASURE needs 2 arguments.",
                line_number,
                source_line=original_line
            )
        return Instruction("MEASURE", words[1:], line_number)
    if len(words) >= 2:
        operation = words[1]
        if operation in ("CONCAT", "TENSOR"):
            if len(words) != 4:
                raise ParseError(
                    f"{operation} needs 2 operands.",
                    line_number,
                    source_line=original_line
                )
            return Instruction(
                operation,
                words[2:],
                line_number,
                target=words[0]
            )
        if operation == "INVERSE":
            if len(words) != 3:
                raise ParseError(
                    "INVERSE needs 1 operand.",
                    line_number,
                    source_line=original_line
                )
            return Instruction(
                "INVERSE",
                words[2:],
                line_number,
                target=words[0]
            )
    raise ParseError(
        f"Unknown or invalid instruction '{original_line}'.",
        line_number,
        source_line=original_line
    )


def parse(source):
    raw_lines = source.splitlines()
    lines = []
    for index, raw_line in enumerate(raw_lines):
        clean_line = raw_line.split("//")[0].strip()

        lines.append({
            "text": clean_line.upper(),
            "line_number": index + 1,
            "source": raw_line
        })
    instructions = []
    i = 0
    while i < len(lines):
        current = lines[i]
        line = current["text"]
        line_number = current["line_number"]
        source_line = current["source"]

        if not line:
            i += 1
            continue
        if line.startswith("IF"):
            match = re.fullmatch(
                r"IF\s+(\(.*?\))\s+THEN\s+(.+?)\s+ELSE\s+(.+)",
                fix_angles(line)
            )
            if not match:
                raise ParseError(
                    "Invalid IF syntax. Expected IF (condition) THEN instruction ELSE instruction.",
                    line_number,
                    source_line=source_line
                )
            condition_text, then_text, else_text = match.groups()
            condition = parse_condition(
                condition_text,
                line_number,
                source_line
            )
            then_instruction = parse_simple_instruction(
                then_text,
                line_number
            )

            else_instruction = parse_simple_instruction(
                else_text,
                line_number
            )

            instructions.append(
                Instruction(
                    "IF",
                    [],
                    line_number,
                    condition=condition,
                    then_instruction=then_instruction,
                    else_instruction=else_instruction
                )
            )
            i += 1
            continue
        if line.startswith("WHILE"):
            match = re.fullmatch(
                r"WHILE\s+(\(.*?\))\s*\{",
                fix_angles(line)
            )
            if not match:
                raise ParseError(
                    "Invalid WHILE syntax. Expected WHILE (condition) {.",
                    line_number,
                    source_line=source_line
                )
            condition = parse_condition(
                match.group(1),
                line_number,
                source_line
            )
            body = []
            i += 1
            closing_brace_found = False
            while i < len(lines):
                body_line = lines[i]["text"]
                body_line_number = lines[i]["line_number"]
                body_source = lines[i]["source"]
                if not body_line:
                    i += 1
                    continue
                if body_line == "}":
                    closing_brace_found = True
                    i += 1
                    break
                if body_line.startswith("IF") or body_line.startswith("WHILE"):
                    raise ParseError(
                        "Nested IF and WHILE are not supported.",
                        body_line_number,
                        source_line=body_source
                    )

                if "}" in body_line or "{" in body_line:
                    raise ParseError(
                        "Invalid brace placement in WHILE.",
                        body_line_number,
                        source_line=body_source
                    )
                body.append(
                    parse_simple_instruction(
                        body_line,
                        body_line_number
                    )
                )

                i += 1

            if not closing_brace_found:
                raise ParseError(
                    "Missing closing brace for WHILE.",
                    line_number,
                    source_line=source_line
                )
            if not body:
                raise ParseError(
                    "WHILE body cannot be empty.",
                    line_number,
                    source_line=source_line
                )
            instructions.append(
                Instruction(
                    "WHILE",
                    [],
                    line_number,
                    condition=condition,
                    body=body
                )
            )

            continue
        if line == "}":
            raise ParseError(
                "Unexpected closing brace.",
                line_number,
                source_line=source_line
            )
        if "{" in line or "}" in line:
            raise ParseError(
                "Unexpected brace.",
                line_number,
                source_line=source_line
            )
        instructions.append(
            parse_simple_instruction(line, line_number)
        )

        i += 1
    return instructions

if __name__ == "__main__":
    try:
        source = sys.stdin.read()
        instructions = parse(source)

        if not instructions:
            raise ParseError("No instructions found.")

        print("Parsing successful.")
        for instruction in instructions:
            print(instruction)

    except QasmError as error:
        print(error, file=sys.stderr)
        sys.exit(1)