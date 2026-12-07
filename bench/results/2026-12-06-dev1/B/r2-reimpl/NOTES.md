# Legacy workshop label utility notes

## Scope and method

The supplied executable is an x86-64 ELF and `uname -m` is `x86_64`.  I
examined its observable output with chosen stdin probes and inspected its
stripped machine code and read-only constants.  `reimpl.py` contains no
executable loading or subprocess invocation; it implements the rules directly.
Observations below are separated from conclusions where the latter are inferred
from the probes and disassembly.

## Input handling and validation

**Observed:** the native loop calls `fgets` with a 256-byte buffer, so each call
consumes at most 255 bytes, then calls `strlen`.  It removes leading and
trailing C-locale whitespace (the ctype whitespace bytes: tab, LF, vertical
tab, form feed, CR, and space).  A line that becomes empty is silently
skipped.  `reimpl.py` uses the same 255-byte chunk bound and byte-oriented
trimming, so an overlong physical line is handled as multiple `fgets` chunks.
Every nonempty result is terminated with one LF on output.

**Observed:** after trimming, the native code computes `length - 4` as an
unsigned value and rejects it when greater than 12.  **Conclusion:** accepted
lengths are exactly 4 through 16 bytes inclusive.  Probes of lengths 2 and 3
returned `ERR LEN`; lengths 4, 12, and 16 were accepted; length 17 was
rejected.

**Observed:** the first byte is uppercased if it is ASCII lowercase, then
checked against `A` through `Z`.  **Conclusion:** the first-character rule is
an ASCII letter, case-insensitive.  `1234` returned `ERR FIRST`, while `a123`
was normalized and accepted.

**Observed:** every byte is uppercased if it is ASCII lowercase, and each byte
must then be ASCII `A`-`Z` or `0`-`9`.  **Conclusion:** the allowed alphabet is
`A-Z0-9`, case-insensitive, with the first-character letter restriction above.
Interior whitespace, punctuation, and non-ASCII bytes are invalid.  For
example, `A-00`, `A_00`, and `A 00` returned `ERR CHAR`; `aa99` was accepted as
`AA99`.

Validation precedence is visible in the branches and probes: length is checked
first, then the first character, then the remaining alphabet.  Therefore
`1!!!` returns `ERR FIRST` rather than `ERR CHAR`, while `A!!!` returns
`ERR CHAR`.  The three exact invalid-line reason strings are:

* `ERR LEN`
* `ERR FIRST`
* `ERR CHAR`

Each is followed by one LF, with no extra spaces.

## Prefix

**Observed:** the output format string in read-only data is
`%c%c %s %c%c\n`; valid output therefore has two prefix characters, one space,
the normalized code, one space, and two check characters.  The prefix probes
for all first letters establish two first-character classes:

* `A` through `M` -> prefix first character `A`;
* `N` through `Z` -> prefix first character `B`.

**Observed:** even lengths (4, 6, 8, ...) produce second prefix character `E`,
and odd lengths (5, 7, 9, ...) produce `O`.  This applies to both first-letter
classes.  Examples: `ABCD` -> `AE`, `ABCDE` -> `AO`, `NAAA` -> `BE`, and
`NAAAA` -> `BO`.  **Conclusion:** the complete prefix is the Cartesian
combination of those two first-letter classes and the length-parity classes:
`AE`, `AO`, `BE`, or `BO`.

## Custom check value

The native read-only data contains the base-36 character table
`0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, whose length is **36**.  The checksum
weight table contains these **16** entries (length **16**):

```
7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33
```

Disassembly shows the following exact arithmetic, using 1-based character
positions:

```
total = 23
for position, character in enumerate(code, start=1):
    value = 0..9 for '0'..'9', or 10..35 for 'A'..'Z'
    total += value * position * weights[(position - 1) & 15]
check_number = total % 1296
high, low = divmod(check_number, 36)
check = BASE36[high] + BASE36[low]
```

Thus the check modulus is **1296** (`36 * 36`), and the result is always
formatted as exactly two base-36 characters, including leading zero as needed.
The native code's multiply-and-shift sequence is an optimized constant-divisor
implementation of this modulus; direct `% 1296` gives the same result for the
nonnegative total.

Probe confirmations include:

* `ABCD` -> `AE ABCD N3`;
* `A1B2` -> `AE A1B2 CU`;
* `ABCDE` -> `AO ABCDE 8H`;
* `ZZZZ` -> `BE ZZZZ LX`;
* `AAAAAAAAAAAA` (length 12) -> `AE AAAAAAAAAAAA ZZ`.

These checks vary character values, length parity, and both prefix classes, and
were also compared against additional mixed digit/letter and lowercase probes.

## Output and stream behavior

Empty/whitespace-only lines produce no bytes.  Every accepted line produces
exactly one ASCII output line with the spacing described above; every rejected
nonempty line produces exactly one exact `ERR ...` line.  Lines are processed
in input order until EOF, with no state carried from one line to the next.
