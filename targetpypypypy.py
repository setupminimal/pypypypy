#!/usr/bin/env pypy

import sys
import os


def entry_point(argv):
    try:
        filename = argv[1]
    except IndexError:
        print("You must supply a file name")
        return 1

    program_contents = ""

    in_file = os.open(filename, os.O_RDONLY, 0777)
    while True:
        read = os.read(in_file, 4096)
        if len(read) == 0:
            break
        program_contents += read
    os.close(in_file)

    # Prepare a version of pypy that only executes
    # the target file
    os.mkdir('build')
    file = os.open('build/targetspecialized.py', os.O_RDWR | os.O_CREAT, 0777)

    os.write(file, """
import sys
import os

def entry_point(argv):
    # Ignore argv for now, we want to run the original input
    try:
        space.startup()
        w_script = space.newtext(""")
    os.write(file, '"""\n')
    os.write(file, program_contents)
    os.write(file, '"""\n')
    os.write(file, """)
        # TODO actually call the new script
    except OperationError as e:
        debug("Operation error")
        return 1
    finally:
        space.finish()

def target(*args):
    return entry_point, None

if __name__ == '__main__':
    entry_point(sys.argv)

""")

    os.close(file)

    # Use pypy to interpret rpython, translating that target

    return 0


def target(*args):
    return entry_point, None


if __name__ == "__main__":
    entry_point(sys.argv)
