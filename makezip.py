#!/usr/bin/env python3

import zipfile
import os
import shutil

if "pypy.zip" not in os.listdir("."):
    with zipfile.ZipFile("pypy.zip", "w") as zip:
        for path, _, files in os.walk("pypy"):
            for file in files:
                zip.write(os.path.join(path, file))

with open("pypypypy", "wb") as out:
    with open("targetpypypypy-c", "rb") as exe:
        shutil.copyfileobj(exe, out)
    with open("pypy.zip", "rb") as zip:
        shutil.copyfileobj(zip, out)
