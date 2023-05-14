#!/usr/bin/env python3

"""
This builds a nested series of interpreters and
converts them into a compiler using pypypypy.

Each interpreter must treat its first argument
as the script to run, and pass successive arguments
to the interpreted program

Invoke it like:

makecompiler language

and it will search in 'interpreters' to find a nested
sequence of interpreters from python -> language
"""

import os

interpreters = os.listdir("interpreters")

map = dict()

for i in interpreters:
    to, fro = i.split(".")
    map[to] = fro

import sys

at = sys.argv[1]
steps = []
while at != "py":
    steps.append(at + "." + map[at])
    at = map[at]

steps.reverse()


def hexify(s):
    digits = "0123456789ABCDEF"
    out = ""
    for c in s:
        hi = ord(c) / 16
        lo = ord(c) % 16
        out += digits[hi] + digits[lo]
    return out


interpreters = []
for step in steps:
    with open("interpreters/" + step, "r") as f:
        interpreters.append(hexify(f.read()))

interpreters = "', '".join(interpreters)

template = """
import sys

interpreters = ['INTERPRETERS']

def unhexify(s):
    out = ''
    while s:
        cs = s[:2]
        s = s[2:]
        out += chr(int(cs, 16))
    return out

interpreters = [unhexify(x) for x in interpreters]

__name__ = '__not_main__'
eval(compile(interpreters[0], '', 'exec'))

main(interpreters + sys.argv[1:])
"""

with open("compiler.py", "w") as f:
    f.write(template.replace("INTERPRETERS", interpreters))

os.system("./pypypypy compiler.py")
os.system("rm compiler.py")
