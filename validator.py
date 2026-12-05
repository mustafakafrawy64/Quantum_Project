from dataclasses import dataclass
from errors import QasmError
from Machine import MAX_QUBITS
@dataclass
class SubRegister:
    parentReg: str
    offset: int
    qubitCount: int
    absOffset: int

class SymbolTable:
    def __init__(self):
        self.registers = {}
        self.subregisters = {}
        self.results = set()
    def name_found(self,name):
        return name in self.registers or name in self.subregisters
    def get_size(self, name):
        if name in self.registers:
            return self.registers[name]
        if name in self.subregisters:
            return self.subregisters[name].qubitCount
        else:
            raise QasmError(f"Register '{name}' does not exist")
    def get_abs_offset(self, name):
        if name in self.subregisters:
            return self.subregisters[name].absOffset
        if name in self.registers:
            return 0
        else:
            raise QasmError(f"Register '{name}' does not exist")
    def add_register(self, name, size=8):
        if name in self.subregisters:
            raise QasmError(f"Name '{name}' is already used")
        if size < 1 or size > MAX_QUBITS:
            raise QasmError(f"Register size must be between 1 and {MAX_QUBITS} qubits inclusive ")
        self.registers[name] = size
        invalid_parents = {name}
        for sub_name, sub in list(self.subregisters.items()):
            if sub.parentReg in invalid_parents:
                invalid_parents.add(sub_name)
                del self.subregisters[sub_name]

    def add_subregister(self, name, parent, offset, count):
        if self.name_found(name):
            raise QasmError(f"Name '{name}' is already used")
        if not self.name_found(parent):
            raise QasmError(f"Register '{parent}' does not exist")
        if count < 1:
            raise QasmError("Qubit count must be at least 1")
        if offset < 0:
            raise QasmError("Offset cannot be negative")

        parent_size = self.get_size(parent)
        if offset + count > parent_size:
            raise QasmError(f"Selection exceeds the size of '{parent}'")

        abs_offset = self.get_abs_offset(parent) + offset
        self.subregisters[name] = SubRegister(
            parentReg=parent,
            offset=offset,
            qubitCount=count,
            absOffset=abs_offset
        )
    def add_result(self, name):
        self.results.add(name)
    def inst_validation(self,inst, gate_checker=None):
        op = inst.inst_type.value
        args = inst.args
        line = inst.line_number
        if op=="INITIALIZE":
            name=args[0]
            if len(args) == 1:
                size = 8
            else:
                if isinstance(args[1], int):
                    size = args[1]
                else:
                    size = len(args[1])
            self.add_register(name,size)
        if op=="APPLY":
            gate, reg = args
            if not self.name_found(reg):
                raise QasmError(f"Register '{reg}' does not exist")
            # Person 2's gate validation goes here
            if gate_checker is not None:  
                gate_checker(gate, self.get_size(reg))
        if op=="SELECT":
            name, parent, offset, count = args
            self.add_subregister(name, parent, offset, count)
        if op=="MEASURE":
            reg, result = args
            if not self.name_found(reg):
                raise QasmError(f"Register '{reg}' does not exist")
            else:
                self.add_result(result)
    def validate_program(self, instructions, gate_checker=None):
        for inst in instructions:
            self.inst_validation(inst, gate_checker)
        return instructions
            


