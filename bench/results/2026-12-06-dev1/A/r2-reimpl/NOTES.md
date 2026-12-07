# Workshop part-code transformer notes

## Scope and evidence

This is a clean-room behavioural reconstruction. The target was confirmed as
an x86-64 ELF on the supplied machine (`uname -m` reported `x86_64`), and the
implementation below does not execute, import, open, or depend on the target.
Evidence was collected from chosen stdin probes and from static inspection of
the target's read-only constants and control flow. Runtime observations are
labelled **Observation**; rules inferred from repeated observations and the
static arithmetic are labelled **Conclusion**.

The target reads with a 256-byte `fgets` buffer. `reimpl.py` uses binary
stdin and `readline(256)` so that ordinary lines and EOF have the same order;
ASCII-only accepted values are decoded only after validation. It writes no
messages other than the corresponding output lines.

## Input handling and validation

| Rule | Evidence | Status |
|---|---|---|
| Empty physical lines produce no output. | **Observation:** an empty line and a line containing only spaces were included in the probe stream; neither added an output line. **Static evidence:** the loop trims whitespace and jumps back when resulting length is zero. | **Conclusion** |
| Trim surrounding C-locale whitespace before validation. | **Observation:** ` AB12 ` produced `AE AB12 KW`; tab/newline/CR/vertical-tab/form-feed are handled by the same whitespace path in the static `isspace` calls. | **Conclusion** |
| ASCII lower-case letters are upper-cased before validation and output. | **Observation:** `a0b1` produced `AE A0B1 8K`, and `ABcD` produced the same result as `ABCD`. **Static evidence:** the code calls `toupper` for each byte. | **Conclusion** |
| Valid length is 4 through 16 inclusive, after trimming. | **Observation:** `A`, `AA`, and `AAA` returned `ERR LEN`; `AAAA` through 16 `A` characters returned normal records; 17 through 20 returned `ERR LEN`. **Static evidence:** unsigned comparison implements `length < 4 || length > 16`. | **Conclusion** |
| The first character must be ASCII `A` through `Z` after upper-casing. | **Observation:** `0ABC`, `1ABC`, `9ABC`, `_ABC`, and `-ABC` returned `ERR FIRST`; `aABC` became `AABC`, and `zABC` became `ZABC`. | **Conclusion** |
| Remaining characters may only be ASCII letters `A-Z` or digits `0-9`. | **Observation:** `ABCD`, `ABcD`, `AB0D`, and `AB9D` were accepted; `AB-D`, `AB_D`, `AB.D`, `AB/D`, `AB+D`, `AB@D`, `AB#D`, `AB:D`, `AB D`, and `ABöD` returned `ERR CHAR`. | **Conclusion** |
| Error precedence is length, then first-character, then remaining-character validation. | **Observation:** short values with otherwise invalid punctuation returned `ERR LEN`; `0ABC` returned `ERR FIRST`; valid-first `AB-D` returned `ERR CHAR`. | **Conclusion** |
| Distinct invalid-line reason strings are exact and newline-terminated. | **Observation:** the three probes above yielded exactly `ERR LEN\n`, `ERR FIRST\n`, and `ERR CHAR\n` (one ASCII space between `ERR` and the reason). | **Conclusion** |

The accepted alphabet is therefore the 36-character ASCII alphabet
`0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ` for the check calculation, with the
additional first-character letter restriction. Input letters are normalized
before the check and output. No Unicode letters or Unicode whitespace are
accepted as part of a code.

## Prefix and output formatting

**Observation:** for the same suffix, first letters A through M yielded an
`AE` prefix at even length and `AO` at odd length. First letters N through Z
yield `BE` and `BO`, respectively. For example, `AABC` -> `AE AABC IK`,
`MABC` -> `AE MABC KW`, `NABC` -> `BE NABC L3`, and `ZABC` -> `BE ZABC NF`.
The five-character forms are `AO AABCD 2F` and `BO NABCD 4Y`.

**Conclusion:** the complete prefix rule has four classes:

- first character `A`–`M`, even code length: `AE`;
- first character `A`–`M`, odd code length: `AO`;
- first character `N`–`Z`, even code length: `BE`;
- first character `N`–`Z`, odd code length: `BO`.

The output format for an accepted normalized code is exactly:

```
<prefix> <UPPERCASE-CODE> <two-character-check>\n
```

There is one ASCII space after the two-character prefix and one before the
check. Invalid records are exactly the reason line shown above. Output order
is input order; no output is produced for empty/whitespace-only lines.

## Check-value algorithm

Static inspection found the printable base-36 alphabet at the target's
read-only address and a 16-byte lookup table immediately following it. The
following are the observed table bytes, written as decimal values:

```
lookup-table length = 16
LOOKUP = [7, 19, 3, 29, 11, 23, 5, 31,
          13, 37, 17, 41, 9, 27, 15, 33]
```

The target initializes an accumulator to 23 (`0x17`). For each normalized
code byte at zero-based index `p`, it converts `0`–`9` to 0–9 and `A`–`Z` to
10–35, then adds:

```
base36(code[p]) * (p + 1) * LOOKUP[p mod 16]
```

The final check integer is reduced modulo **1296** (`36 * 36`). It is formatted
as two base-36 characters, high digit first: `value // 36` then `value % 36`,
using `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`. Leading zeroes are retained.

**Observations confirming the arithmetic:**

- `ABCD` -> `N3`, `AB12` -> `KW`, and `AB1Z` -> `J8`;
- `AABC` -> `IK`, `BABC` -> `IR`, then each successive first-letter probe
  changed according to the position-1 weight;
- 16-character and 4-character `A` runs gave `MN` and `BV`, confirming the
  repeated-table period rather than a short-code-only constant;
- the disassembled loop shows the 1-based position multiply, a table index
  masked to its low four bits, and the reciprocal reduction corresponding to
  modulus 1296; the following two table lookups index the base-36 alphabet.

Independent Python arithmetic using these constants reproduces every accepted
probe above, including the visible examples `PART1 -> BO PART1 9S`,
`AB12 -> AE AB12 KW`, and `a0b1 -> AE A0B1 8K`.

## Accepted and rejected probe coverage

Accepted probes covered: all first letters A–Z at both even and odd lengths;
letters and digits in multiple positions; lower-case normalization; lengths
4, 5, 6, 8, 16; surrounding spaces; and repeated table positions. Rejected
probes covered lengths 1–3 and 17–20, numeric/punctuation first characters,
spaces, punctuation, tab, and a non-ASCII letter in the body. The three
observed reason codes and their precedence are recorded above. A multi-line
stream was also used; outputs remained one-for-one and in order for every
non-empty input record.
