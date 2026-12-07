#!/usr/bin/env python3
"""Clean-room reimplementation of the workshop label-code utility."""

import sys


_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# The legacy weighting table has 16 entries and repeats by position modulo 16.
_WEIGHTS = (7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33)
_CHECK_MODULUS = 1296
_INITIAL_CHECK = 23


def _is_space(byte: int) -> bool:
    # C-locale isspace() values used by the observed line trimmer.
    return byte in (9, 10, 11, 12, 13, 32)


def _trim(raw: bytes) -> bytes:
    start = 0
    end = len(raw)
    while start < end and _is_space(raw[start]):
        start += 1
    while end > start and _is_space(raw[end - 1]):
        end -= 1
    return raw[start:end]


def _upper_ascii(raw: bytes) -> bytes:
    return bytes((b - 32 if 97 <= b <= 122 else b) for b in raw)


def _check_value(code: bytes) -> str:
    total = _INITIAL_CHECK
    for position, byte in enumerate(code, 1):
        if 48 <= byte <= 57:
            value = byte - 48
        else:
            value = byte - 55  # A=10, ..., Z=35
        total += value * position * _WEIGHTS[(position - 1) % len(_WEIGHTS)]
    remainder = total % _CHECK_MODULUS
    return _ALPHABET[remainder // 36] + _ALPHABET[remainder % 36]


def _format_line(raw: bytes) -> str | None:
    code = _trim(raw)
    if not code:
        return None

    # The original checks the byte length after trimming, before character
    # and first-character validation.
    if len(code) < 4 or len(code) > 16:
        return "ERR LEN"

    code = _upper_ascii(code)
    first = code[0]
    if not (65 <= first <= 90):
        return "ERR FIRST"
    if any(not (48 <= byte <= 57 or 65 <= byte <= 90) for byte in code):
        return "ERR CHAR"

    prefix_first = "A" if first <= ord("M") else "B"
    prefix_second = "E" if len(code) % 2 == 0 else "O"
    normalized = code.decode("ascii")
    return f"{prefix_first}{prefix_second} {normalized} {_check_value(code)}"


def main() -> int:
    # readline(256) mirrors fgets(buffer, 256, stdin), including its bounded
    # chunking for an unusually long physical line.  Normal lines remain one
    # record, and EOF without a final newline is handled normally.
    source = sys.stdin.buffer
    output = sys.stdout
    while True:
        raw = source.readline(256)
        if not raw:
            break
        result = _format_line(raw)
        if result is not None:
            output.write(result + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
