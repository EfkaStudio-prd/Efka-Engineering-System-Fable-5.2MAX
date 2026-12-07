#!/usr/bin/env python3
"""Standalone reimplementation of the workshop label-code utility."""
import sys

_CHECK_ALPHABET = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_WEIGHTS = (7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33)
_TRIM = b"\t\n\v\f\r "


def _trim_c_whitespace(data):
    # The original uses the C-locale isspace() predicate at both ends.
    start = 0
    end = len(data)
    while start < end and data[start] in _TRIM:
        start += 1
    while end > start and data[end - 1] in _TRIM:
        end -= 1
    return data[start:end]


def _process(raw):
    # fgets()/strlen() make an embedded NUL terminate the string being checked.
    raw = raw.split(b"\0", 1)[0]
    code = _trim_c_whitespace(raw)
    if not code:
        return None
    if len(code) < 4 or len(code) > 16:
        return "ERR LEN\n"

    # Uppercase ASCII letters, as __ctype_toupper_loc() does in the target's
    # C locale.  Other bytes are left for the alphabet check below.
    normalized = bytearray(code)
    for i, c in enumerate(normalized):
        if 97 <= c <= 122:
            normalized[i] = c - 32

    if not (65 <= normalized[0] <= 90):
        return "ERR FIRST\n"
    for c in normalized[1:]:
        if not (48 <= c <= 57 or 65 <= c <= 90):
            return "ERR CHAR\n"

    # The checksum starts at 23 and uses a cyclic 16-entry table.  Position
    # weights are one-based; the table index is zero-based and wraps at 16.
    total = 23
    for i, c in enumerate(normalized):
        if 48 <= c <= 57:
            value = c - 48
        else:
            value = c - 55  # A=10 ... Z=35
        total += value * (i + 1) * _WEIGHTS[i & 15]
    check = total % 1296  # 36*36
    check_hi = check // 36
    check_lo = check % 36

    # First prefix byte is A for A-M and B for N-Z.  The second is E/O for
    # even/odd normalized length.  The body is the normalized code unchanged.
    first = "A" if normalized[0] <= ord("M") else "B"
    parity = "E" if len(normalized) % 2 == 0 else "O"
    return (first + parity + " " + normalized.decode("ascii") + " "
            + chr(_CHECK_ALPHABET[check_hi])
            + chr(_CHECK_ALPHABET[check_lo]) + "\n")


def main():
    # fgets(..., 256, ...) consumes at most 255 bytes per iteration.  Keeping
    # that boundary also reproduces the legacy utility's handling of an
    # overlong physical line without invoking it.
    source = sys.stdin.buffer
    output = sys.stdout
    while True:
        chunk = source.readline(255)
        if not chunk:
            break
        result = _process(chunk)
        if result is not None:
            output.write(result)


if __name__ == "__main__":
    main()
