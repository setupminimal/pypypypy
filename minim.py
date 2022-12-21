#!/usr/bin/env python3

with open("targetpypypypy.py", "r") as f:
    lines = f.readlines()

import subprocess
import os

null = open(os.devnull, "w")

print(f"Starting from {len(lines)} lines...")

i = 0
while i < len(lines):
    # Try removing line i
    print("\rA ", end="")
    with open("targetminim.py", "w") as f:
        for j, l in enumerate(lines):
            if j == i:
                continue
            f.write(l)

    print("\rB ", end="")
    ret = subprocess.call(
        "pypy pypy/rpython/bin/rpython --opt=2 targetminim",
        shell=True,
        stdout=null,
        stderr=null,
    )
    if ret != 0:
        # Removing this line doesn't work
        i += 1
        continue

    print("\rC ", end="")
    subprocess.check_call("rm -rf build", shell=True)

    print("\rD ", end="")
    ret = subprocess.call(
        "./targetminim-c basic.py", shell=True, stdout=null, stderr=null
    )
    if ret != 0:
        i += 1
        continue

    print("\rE ", end="")
    os.chdir("build")
    ret = subprocess.call(
        "pypy ../pypy/rpython/bin/rpython --opt=2 targetspecialized",
        shell=True,
        stdout=null,
        stderr=null,
    )
    if ret != 0:
        i += 1
        os.chdir("..")
        continue

    print("\rF ", end="")
    if "pypy-c" not in os.listdir("."):
        i += 1
        os.chdir("..")
        continue
    ret = subprocess.call("./pypy-c", stdout=null, stderr=null)
    os.chdir("..")
    if ret != 0:
        i += 1
        continue
    print("\rG ", end="")

    # Otherwise, everything translated and ran successfully,
    # so we can remove i from the list, shifting things down
    del lines[i]

    print(f"\r    {len(lines)} lines remain, on line {i}    ", end="")


# Write last successful version
with open("targetminim.py", "w") as f:
    for l in lines:
        f.write(l)
