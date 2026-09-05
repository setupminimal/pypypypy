#!/bin/sh
# Run a command and assert that its combined stdout+stderr, with trailing
# newlines stripped, matches an expected string.
#
# Usage: check_output.sh <test-name> <expected-output> <command> [args...]

set -u

name="$1"
expected="$2"
shift 2

actual="$("$@" 2>&1)"
status=$?

if [ "$status" -ne 0 ]; then
    echo "FAIL: $name (command exited with status $status)"
    echo "  output: $actual"
    exit 1
fi

if [ "$actual" = "$expected" ]; then
    echo "PASS: $name"
else
    echo "FAIL: $name"
    printf '  expected: %s\n' "$expected" | cat -A
    printf '  actual:   %s\n' "$actual" | cat -A
    exit 1
fi
