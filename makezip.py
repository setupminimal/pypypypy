#!/usr/bin/env python3

import zipfile
import os
import shutil
import sys

if "pypy.zip" not in os.listdir("."):
    with zipfile.ZipFile("pypy.zip", "w") as zip:
        for path, _, files in os.walk("pypy"):
            if ".hg" in path:
                continue
            for file in files:
                zip.write(os.path.join(path, file))

with open(sys.argv[1], "wb") as out:
    with open(sys.argv[2], "rb") as exe:
        shutil.copyfileobj(exe, out)
    with open("pypy.zip", "rb") as zip:
        shutil.copyfileobj(zip, out)
