import numpy as np
from errors import QasmError
from Machine import resolve, update_and_print_state
def exec_measure(m, ins):
    name=ins.args[0]
    target = ins.args[1]
    root,off,k=resolve(m,name)
    state=m.registers[root]
    #calc number of qubits
    n=int(np.log2(len(state)))
    norm=np.sum(np.abs(state)** 2)
    #check normalization
    if not np.isclose(norm, 1.0):
        raise QasmError("State is not normalized.", ins.line_number)
    psi=state.reshape(2**off,2**k,2**(n-off-k))
    prob=(np.abs(psi)**2).sum(axis=(0, 2))
    m_out=m.rng.choice(2**k,p=prob / prob.sum())
    r = np.zeros_like(psi)
    r[:, m_out, :] = (psi[:, m_out, :] / np.sqrt(prob[m_out]))
    state = r.reshape(-1)
    update_and_print_state(m, root, state)
    bits=format(m_out, f"0{k}b")
    m.results[target]=bits
    print(f"Res = {bits}")