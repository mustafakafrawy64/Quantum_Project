
import numpy as np
from errors import QasmError
from Operators import getOperator, isUnitary, numQubits
from Machine import resolve



def ApplyGate(state, U, offset, k, n): #APPLY gate implementation using replace method to reduce matrix size

    if offset < 0 or k < 1 or offset + k > n:
        raise QasmError("Invalid qubit selection.")

    if U.shape != (2 ** k, 2 ** k):
        raise QasmError("Operator size does not match selected qubits.")


    reshaped_state = state.reshape(
        2 ** offset,
        2 ** k,
        2 ** (n - offset - k)
    )

    new_state = np.zeros_like(reshaped_state, dtype=complex)

    for before in range(2 ** offset):
        for after in range(2 ** (n - offset - k)):
            new_state[before, :, after] = (
                    U @ reshaped_state[before, :, after]
            )

    return new_state.reshape(-1)


def ApplyFullMatrix(U, offset, k, n): #Apply gate without reshape (used for testing only)

    before = np.eye(2 ** offset, dtype=complex)
    after = np.eye(2 ** (n - offset - k), dtype=complex)

    return np.kron(before, np.kron(U, after))



def ExecApply(m, ins):
    args = ins.args
    line = getattr(ins, "line_number", getattr(ins, "line_no", None))

    if len(args) != 2:
        raise QasmError("APPLY needs 2 arguments APPLY U R", line)

    op_name = args[0]
    reg_name = args[1]

    U = getOperator(op_name, m.operators, line)

    if not isUnitary(U):
        raise QasmError(f"{op_name} is not unitary.", line)

    try:
        root, offset, k = resolve(m, reg_name) #Get the root register and selected qubits
    except QasmError:
        raise QasmError(f"{reg_name} does not exist.", line)

    state = m.registers[root]
    n = int(np.log2(len(state)))
    operator_qubits = numQubits(U) #Check operator size

    if operator_qubits != k:
        raise QasmError(f"{op_name} acts on {operator_qubits} qubit(s) but {reg_name} has {k} qubit(s).",line )

    new_state = ApplyGate(state, U, offset, k, n)
    probability = np.sum(np.abs(new_state) ** 2) # Check if state is still normalized

    if not np.isclose(probability, 1.0):
        raise QasmError("state is not normalized.", line)

    m.registers[root] = new_state #Update original register

    print(new_state)
