#!/usr/bin/env python3

"""

Compiler.py: (interpreter in python) -> (interpreter as native executable)
Specializer: (interpreter in python) -> (compiler as native executable)

Note: The interpreter should be importable without side effects,
and define a function interpret(source).

"""

import sys
import compyle
import os

template = r"""
import sys
import os
import compyle
import base64

if len(sys.argv) < 2:
    print("Please supply the name of the program to compile")
    sys.exit(1)

out_name = os.path.basename(sys.argv[1])
out_name = out_name[: out_name.index(".")]

with open(sys.argv[1], 'r') as f:
    program = f.read()

template = r'''
import base64
__name__ = 'not main'

INTERPRETER_SOURCE

interpret(base64.b64decode('PROGRAM_SOURCE'))
'''

compyle.compyle(template.replace('PROGRAM_SOURCE', base64.b64encode(program)), out_name)
"""


def specialize(source, out_name):
    compyle.compyle(template.replace("INTERPRETER_SOURCE", source), out_name)


if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Please supply the name of the script to specialize")
        sys.exit(1)

    to_specialize = sys.argv[1]
    out_name = os.path.basename(to_specialize)
    out_name = out_name[: out_name.index(".")]

    with open(to_specialize, "r") as f:
        source = f.read()

    specialize(source, out_name)
