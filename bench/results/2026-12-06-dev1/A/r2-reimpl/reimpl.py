#!/usr/bin/env python3
"""Clean-room reimplementation of the workshop part-code transformer."""
import sys

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOOKUP = (7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33)
MODULUS = 36 * 36


def trim_ascii_space(line):
    """Match the original C-locale isspace trimming on one input chunk."""
    # fgets/strlen treat a NUL as the end of the C string.  The normal input
    # dialect is text, but preserving that detail costs nothing.
    line = line.split(b"\0", 1)[0]
    while line and line[-1] in b"\t\n\v\f\r ":
        line = line[:-1]
    start = 0
    while start < len(line) and line[start] in b"\t\n\v\f\r ":
        start += 1
    return line[start:]


def transform(line):
    value = trim_ascii_space(line)
    if not value:
        return ""

    length = len(value)
    if length < 4 or length > 16:
        return "ERR LEN\n"

    # C toupper in the execution locale changes ASCII a-z only.
    value = bytes(c - 32 if 97 <= c <= 122 else c for c in value)
    if not (65 <= value[0] <= 90):
        return "ERR FIRST\n"
    if any(not (65 <= c <= 90 or 48 <= c <= 57) for c in value[1:]):
        return "ERR CHAR\n"

    total = 0x17
    for pos, c in enumerate(value):
        digit = c - 48 if 48 <= c <= 57 else c - 55
        total += digit * (pos + 1) * LOOKUP[pos % len(LOOKUP)]
    check = total % MODULUS
    check_text = ALPHABET[check // 36] + ALPHABET[check % 36]

    group = "A" if value[0] <= ord("M") else "B"
    parity = "E" if length % 2 == 0 else "O"
    return f"{group}{parity} {value.decode('ascii')} {check_text}\n"


def main():
    # A bounded read matches the original fgets( ..., 256, stdin) behaviour:
    # unusually long physical lines are processed as successive chunks.
    source = sys.stdin.buffer
    output = sys.stdout
    while True:
        chunk = source.readline(256)
        if not chunk:
            break
        output.write(transform(chunk))


if __name__ == "__main__":
    main()
