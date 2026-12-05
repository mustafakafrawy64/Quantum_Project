
import numpy as np
from dataclasses import dataclass
from types import SimpleNamespace
from errors import QasmError
from Operators import checkOperatorInstruction


MAX_QUBITS = 10


@dataclass
class SubRegister:
    root: str
    offset: int
    count: int

class Machine:
    def __init__(self):
        self.registers = {}
        self.subregisters = {}
        self.operators = {}
        self.rng = np.random.default_rng()
        self.results = {}

# ---------------- BIT HELPERS ----------------

def bits_to_index(bits):
    if not isinstance(bits, str) or not bits or any(bit not in "01" for bit in bits):
        raise QasmError("Invalid bit string.")

    return int(bits, 2)


def index_to_bits(index, n):
    if n < 1:
        raise QasmError("Number of bits must be at least 1.")

    if index < 0 or index >= 2 ** n:
        raise QasmError("Index is outside the valid range.")

    return format(index, f"0{n}b")


def basis_state(bits):
    index = bits_to_index(bits)

    state = np.zeros(2 ** len(bits), dtype=complex)
    state[index] = 1

    return state



def get_subregister_state(m, root, offset, count):
    state = m.registers[root]
    n = int(np.log2(len(state)))
    tensor_state = state.reshape([2] * n)
    selected = list(range(offset, offset + count))
    remaining = [i for i in range(n) if i not in selected]
    reordered = np.transpose(tensor_state, selected + remaining)
    matrix = reordered.reshape(2 ** count, -1)
    
    return matrix @ matrix.conj().T





def update_and_print_state(m, root, new_state):
    def snapshot():
        states = {root: m.registers[root].copy()}

        for name, sub in m.subregisters.items():
            if sub.root == root:
                states[name] = get_subregister_state(
                    m, root, sub.offset, sub.count
                ).copy()

        return states

    def format_state(state):
        n = int(np.log2(len(state)))
        terms = []

        for i, amplitude in enumerate(state):
            if abs(amplitude) < 1e-10:
                continue

            bits = format(i, f"0{n}b")
            real = amplitude.real

            if abs(amplitude.imag) > 1e-10:
                coefficient = f"({amplitude})"
            elif np.isclose(real, 1):
                coefficient = ""
            elif np.isclose(real, -1):
                coefficient = "-"
            else:
                coefficient = f"{real:g}"

            terms.append(f"{coefficient}|{bits}>")

        return "+".join(terms) or "0"

    before = snapshot()
    m.registers[root] = new_state.copy()
    after_states = snapshot()

    for name, after in after_states.items():
        if not np.allclose(before[name], after):
            if name == root:
                print(f"|{name}> = {format_state(after)}")
            else:
                print(f"SubRegister {name} state:")
                print(after)



# ---------------- INITIALIZE ----------------

def exec_initialize(m, ins):
    args = ins.args
    line = ins.line_number

    name = args[0]

    if len(args) == 1:
        bits = "0" * 8

    else:
        value = args[1]

        if isinstance(value, int):
            if value < 1:
                raise QasmError("Register must contain at least 1 qubit.", line)

            if value > MAX_QUBITS:
                raise QasmError(
                    f"Register cannot contain more than {MAX_QUBITS} qubits.",
                    line
                )
            bits = "0" * value
        else:
            bits = str(value).strip()

            if bits.startswith("[") and bits.endswith("]"):
                bits = bits[1:-1]

            if not bits or any(bit not in "01" for bit in bits):
                raise QasmError("Invalid initialization bit string.", line)
    n = len(bits)
    if n < 1:
        raise QasmError("Register must contain at least 1 qubit.", line)
    if n > MAX_QUBITS:
        raise QasmError(
            f"Register cannot contain more than {MAX_QUBITS} qubits.",
            line
        )
    state = basis_state(bits)

    m.registers[name] = state

    old_subregisters = [
        sub_name
        for sub_name, sub in m.subregisters.items()
        if sub.root == name
    ]
    for sub_name in old_subregisters:
        del m.subregisters[sub_name]

    # print(state)


# ---------------- SELECT / RESOLVE ----------------

def resolve(m, name):
    if name in m.registers:
        state = m.registers[name]
        count = int(np.log2(len(state)))

        return name, 0, count

    if name in m.subregisters:
        sub = m.subregisters[name]

        return sub.root, sub.offset, sub.count

    raise QasmError(f"Register '{name}' does not exist.")


def exec_select(m, ins):
    args = ins.args
    line = ins.line_number

    name, parent, offset, count = args

    if name in m.registers or name in m.subregisters:
        raise QasmError(f"Name '{name}' is already used.", line)

    try:
        root, parent_offset, parent_count = resolve(m, parent)
    except QasmError:
        raise QasmError(f"Register '{parent}' does not exist.", line)

    if offset < 0:
        raise QasmError("Offset cannot be negative.", line)

    if count < 1:
        raise QasmError("Qubit count must be at least 1.", line)

    if offset + count > parent_count:
        raise QasmError(
            f"Selection exceeds the size of '{parent}'.",
            line
        )

    absolute_offset = parent_offset + offset

    m.subregisters[name] = SubRegister(
        root=root,
        offset=absolute_offset,
        count=count
    )

    sub_state = get_subregister_state(
        m, root, absolute_offset, count
    )

    print(f"SubRegister {name} state:")
    print(sub_state)


# ---------------- MACROS ----------------
def exec_macro(m, ins):
    op = ins.inst_type.value
    args = list(ins.args)
    line = ins.line_number


    target = getattr(ins, "target", None)

    if target is None:
        if not args:
            raise QasmError("Missing macro target.", line)

        target = args.pop(0)
    if target in m.registers or target in m.subregisters:
        raise QasmError(f"Name '{target}' is already used.", line)
    if target in m.operators:
        raise QasmError(f"Operator '{target}' is already defined.", line)

    macro_instruction = SimpleNamespace(
        op=op,
        line_no=line,
        target=target,
        args=args
    )
    try:
        checkOperatorInstruction(macro_instruction, m.operators)
    except QasmError:
        raise
    except Exception as error:
        raise QasmError(f"Invalid macro: {error}", line)
    if target not in m.operators:
        raise QasmError(
            f"Macro '{target}' was not created successfully.",
            line
        )
