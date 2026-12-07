#!/usr/bin/env python3
"""Standalone reimplementation of the legacy workshop label utility."""
import sys

# The executable's two lookup tables: base-36 output digits and cyclic weights.
BASE36 = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
WEIGHTS = (7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33)

# C's isspace() in the utility's default (C) locale, for byte-oriented input.
def is_space(byte):
    return byte in (9, 10, 11, 12, 13, 32)


def normalize(raw):
    """Return normalized ASCII bytes or one of the observed error labels."""
    start = 0
    end = len(raw)
    while start < end and is_space(raw[start]):
        start += 1
    while end > start and is_space(raw[end - 1]):
        end -= 1
    if start == end:
        return None

    code = bytearray(raw[start:end])
    if not (4 <= len(code) <= 16):
        return b"ERR LEN"

    # The first-character test is performed after its own case conversion.
    if 97 <= code[0] <= 122:
        code[0] -= 32
    if not (65 <= code[0] <= 90):
        return b"ERR FIRST"

    invalid = False
    for i, value in enumerate(code):
        if 97 <= value <= 122:
            value -= 32
            code[i] = value
        if not ((65 <= value <= 90) or (48 <= value <= 57)):
            invalid = True
    if invalid:
        return b"ERR CHAR"
    return bytes(code)


def label_for(code):
    total = 23
    for index, byte in enumerate(code, 1):
        if 48 <= byte <= 57:
            value = byte - 48
        else:
            value = byte - 55  # A=10, ..., Z=35
        total += value * index * WEIGHTS[(index - 1) & 15]

    # The native code reduces to the same two-base-36-digit remainder.
    check = total % (36 * 36)
    high, low = divmod(check, 36)
    first_prefix = b"A" if code[0] <= ord("M") else b"B"
    second_prefix = b"E" if len(code) % 2 == 0 else b"O"
    return first_prefix + second_prefix + b" " + code + b" " + bytes((BASE36[high], BASE36[low]))


def main():
    # Reading bytes preserves the original utility's byte-oriented C-locale
    # validation (non-ASCII bytes are invalid rather than Unicode characters).
    while True:
        # fgets(..., 256, stdin) consumes at most 255 bytes per call.
        raw = sys.stdin.buffer.readline(255)
        if not raw:
            break
        # fgets() includes a line feed when present; trimming removes it.
        result = normalize(raw)
        if result is None:
            continue
        if result.startswith(b"ERR "):
            sys.stdout.buffer.write(result + b"\n")
        else:
            sys.stdout.buffer.write(label_for(result) + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
