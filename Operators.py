import math
import numpy as np
from errors import QasmError

MAX_QUBITS = 10

#Base gates
def hadamard():
    return np.array([[1, 1],
                     [1, -1]], dtype=complex) / math.sqrt(2)

def cnot():
    return np.array([[1, 0, 0, 0],
                     [0, 1, 0, 0],
                     [0, 0, 0, 1],
                     [0, 0, 1, 0]], dtype=complex)

def phaseShift(theta):
    return np.array([[1, 0],
                     [0, np.exp(1j * theta)]], dtype=complex)

def identity(n):
    return np.eye(n, dtype=complex)


# Helper functions
"""def isPowerOfTwo(n):
    if n < 2:
        return False
    while n % 2 == 0:
        n = n // 2
    return n == 1"""
def isPowerOfTwo(n): # optimized check
    return n > 1 and (n & (n - 1)) == 0

def isUnitary(U):
    # U lazem yob2a square with size 2^k and U * Udagger = I
    if U.ndim != 2 or U.shape[0] != U.shape[1]:
        return False
    size = U.shape[0]
    if not isPowerOfTwo(size):
        return False
    return np.allclose(U @ U.conj().T, np.eye(size))

def numQubits(U):
    # 2^k x 2^k operator by yshta8l on k qubits
    return int(math.log2(U.shape[0]))


#Angle parsing
def checkAngleValue(word, text, line_no): #checking law maktob el angle sa7 ya number ya pi
    if word == "pi":
        return math.pi

    error = QasmError(f"Invalid angle '{text}'. Use only numbers and pi with * or /", line_no)

    if word.endswith("."):
        raise error

    for ch in word:
        if ch not in "0123456789.":
            raise error
    try:
        return float(word)
    except ValueError:
        raise error


def parseAngle(text, line_no=None): #ta7wel el ay 7aga gowa el R(...) le numbers
    s = text.replace(" ", "").lower()
    if s == "":
        raise QasmError("Empty angle in R()", line_no)

    sign = 1
    if s.startswith("-"):
        sign = -1
        s = s[1:]
    elif s.startswith("+"):
        s = s[1:]

    result = 1.0
    for part in s.split("*"):
        words = part.split("/")
        result = result * checkAngleValue(words[0], text, line_no)

        for word in words[1:]:
            divisor = checkAngleValue(word, text, line_no)
            if divisor == 0:
                raise QasmError("Division by zero in angle.", line_no)
            result = result / divisor
    if not math.isfinite(result):
        raise QasmError("Angle must be finite.", line_no)

    return sign * result



#Finding an operator by its name
def checkIdentityName(key):
    return key.startswith("I") and key[1:].isdecimal()

def checkAngleName(key):
    return key.startswith("R(") and key.endswith(")")

def isReservedName(name):
    key = name.upper()
    return key == "H" or key == "CNOT" or checkIdentityName(key) or checkAngleName(key)

def getOperator(name, table, line_no=None):
    key = name.upper()
    if key in table:
        return table[key]

    if key == "H":
        return hadamard()

    if key == "CNOT":
        return cnot()

    if checkIdentityName(key):
        n = int(key[1:])
        if not isPowerOfTwo(n) or n > 2 ** MAX_QUBITS:
            raise QasmError(
                f"'{name}' is not valid the number in I<n> is the matrix size "
                f"and must be power of 2 up to {2 ** MAX_QUBITS}.", line_no)
        return identity(n)

    if checkAngleName(key):
        angle_text = key[2:-1]
        return phaseShift(parseAngle(angle_text, line_no))

    raise QasmError(
        f"Unknown operator", line_no)


# macro operators
def tensor(A, B, line_no=None):
    size = A.shape[0] * B.shape[0]
    if size > 2 ** MAX_QUBITS:
        raise QasmError(
            f"Resulting operator would be exceeding maximum qubits.", line_no)
    return np.kron(A, B)

def concat(U1, U2):
    return U2 @ U1

def inverse(U):
    return U.conj().T

#Validation of APPLY, TENSOR, CONCAT, INVERSE
def checkOperatorInstruction(instr, operators, reg_qubits=None):
    if instr.op == "APPLY":
        checkApply(instr, operators, reg_qubits)
    elif instr.op in ("TENSOR", "CONCAT", "INVERSE"):
        return runMacro(instr, operators)
    return None

def checkApply(instr, operators, reg_qubits):
    line_no = instr.line_no
    if len(instr.args) != 2:
        raise QasmError("APPLY needs 2 arguments (APPLY U R).", line_no)

    op_name = instr.args[0]
    U = getOperator(op_name, operators, line_no)

    if not isUnitary(U):
        raise QasmError(f"{op_name} is not unitary.", line_no)

    k = numQubits(U)
    if reg_qubits is not None and k != reg_qubits:
        raise QasmError(
            f"Size mismatch", line_no)

def runMacro(instr, operators):
    op = instr.op
    line_no = instr.line_no

    needed = 1 if op == "INVERSE" else 2
    if len(instr.args) != needed:
        raise QasmError(f"{op} needs {needed} operand(s), got {len(instr.args)}.", line_no)
    if not instr.target:
        raise QasmError(f"{op} needs a name on the left (e.g. U {op} ...).", line_no)

    key = instr.target.upper()
    if isReservedName(key) or key in operators:
        raise QasmError(f"Operator name is already taken.", line_no)

    A = getOperator(instr.args[0], operators, line_no)

    if op == "INVERSE":
        if not isUnitary(A):
            raise QasmError(f"Operator '{instr.args[0]}' is not unitary.", line_no)
        result = inverse(A)
    else:
        B = getOperator(instr.args[1], operators, line_no)
        if op == "TENSOR":
            result = tensor(A, B, line_no)
        else:   # CONCAT
            if A.shape != B.shape:
                raise QasmError(
                    f"CONCAT needs operators of the same size", line_no)
            result = concat(A, B)

    operators[key] = result
    return result
