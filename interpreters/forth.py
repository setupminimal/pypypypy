#!/usr/bin/env python3

import sys


def forth_print(stack, dictionary):
    print(stack.pop())


def main(args=sys.argv):
    prog = args[1]

    words = prog.split()

    stack = args[2:]
    dictionary = {".": forth_print}

    for word in words:
        if word in dictionary.keys():
            dictionary[word](stack, dictionary)
        elif word.isnumeric():
            stack.append(int(word))
        else:
            print("FORTH ERROR")


if __name__ == "__main__":
    main()
