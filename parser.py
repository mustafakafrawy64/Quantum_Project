import sys
from enum import Enum
import re
def fix_angles(line):
    return re.sub(r"\(([^)]*)\)", lambda m: "(" + m.group(1).replace(" ", "") + ")", line)

text = sys.stdin.read().upper().splitlines()

text = [line.split("//")[0].strip() for line in text]

lines=text


class InstType(Enum):
    INITIALIZE = "INITIALIZE"
    SELECT = "SELECT"
    APPLY = "APPLY"
    MEASURE = "MEASURE"
    CONCAT = "CONCAT"
    TENSOR = "TENSOR"
    INVERSE = "INVERSE"
class Instruction:
   def __init__(self, inst_type, args, line_number):
        self.inst_type = InstType(inst_type.upper())
        self.args = args
        self.line_number = line_number

   def __repr__(self):
        return f"Line {self.line_number}: {self.inst_type.value} {self.args}"
    

Instructions=[]
for i in range(len(lines)):

    words = fix_angles(lines[i]).split()
    if not words:
        continue

    for w in words:
        if w.startswith("R(") and (not w.endswith(")") or w == "R()"):
            print(f"Error: Invalid angle gate '{w}' at line {i+1} (use R(pi/4))")
            sys.exit(1)
    if words[0] == "INITIALIZE" or words[0] == "INITIALIZER":
        if len(words) == 2:
            args = words[1:]

        elif len(words) == 3:
            value = words[2]

            if value.startswith("[") or value.endswith("]"):
                if not (value.startswith("[") and value.endswith("]")):
                    print(f"Error: Invalid bit string in INITIALIZE at line {i+1}")
                    sys.exit(1)

                bits = value[1:-1]

                if not bits or not set(bits) <= {"0", "1"}:
                    print(f"Error: Invalid bit string in INITIALIZE at line {i+1}")
                    sys.exit(1)

                args = [words[1], bits]

            else:
                try:
                    args = [words[1], int(value)]
                except ValueError:
                    print(f"Error: Invalid size in INITIALIZE at line {i+1}")
                    sys.exit(1)

        else:
            print(f"Error: Invalid number of arguments for INITIALIZE instruction '{lines[i]}' at line {i+1}")
            sys.exit(1)

        Instructions.append(Instruction("INITIALIZE", args, i+1))

    elif words[0]=="SELECT":
        if len(words) ==5:
            try:
                args = [words[1], words[2], int(words[3]), int(words[4])]
                Instructions.append(Instruction("SELECT", args, i+1))
            except ValueError:
                print(f"Error: Invalid argument types for SELECT at line {i+1}")
                sys.exit(1)
        else:
             print(f"Error: Invalid number of arguments for SELECT instruction '{lines[i]}' at line {i+1}")
             sys.exit(1)    
    elif words[0]=="APPLY":
        if len(words) == 3:
            Instructions.append(Instruction("APPLY", words[1:], i+1))
        else:
             print(f"Error: Invalid number of arguments for APPLY instruction '{lines[i]}' at line {i+1}")
             sys.exit(1)
    elif words[0]=="MEASURE":
        if len(words) == 3:
            Instructions.append(Instruction("MEASURE", words[1:], i+1))
        else:
             print(f"Error: Invalid number of arguments for MEASURE instruction '{lines[i]}' at line {i+1}")
             sys.exit(1)
    else:
        if len(words) > 2:
            if words[1]=="CONCAT":
                    if len(words) == 4:
                        Instructions.append(Instruction("CONCAT", [words[0]]+words[2:], i+1))
                    else:
                        print(f"Error: Invalid number of arguments for CONCAT instruction '{lines[i]}' at line {i+1}")
                        sys.exit(1)    
            elif words[1]=="TENSOR":
                    if len(words) == 4:
                        Instructions.append(Instruction("TENSOR", [words[0]]+words[2:], i+1))
                    else:
                        print(f"Error: Invalid number of arguments for TENSOR instruction '{lines[i]}' at line {i+1}")
                        sys.exit(1)
            elif words[1]=="INVERSE":
                    if len(words) == 3:
                        Instructions.append(Instruction("INVERSE", [words[0]]+words[2:], i+1))
                    else:
                        print(f"Error: Invalid number of arguments for INVERSE instruction '{lines[i]}' at line {i+1}")
                        sys.exit(1)
                        
            else:
                print(f"Error: Invalid instruction '{lines[i]}' at line {i+1}")
                sys.exit(1)        

        else:
            print(f"Error: Unknown Command  '{lines[i]}' at line {i+1}")
            sys.exit(1)



print (Instructions)