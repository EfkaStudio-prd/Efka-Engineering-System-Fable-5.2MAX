# `legacy_tool` observations and reimplementation

I first checked `uname -m`: it reports `x86_64`, matching the supplied ELF's
x86-64 architecture.  The executable was used only as a probe during
reverse-engineering; `reimpl.py` contains no subprocess, OS command, dynamic
loading, or executable-file access.

## Input and validation rules

These are observations from differential probes, followed by the conclusion
used in the implementation.

* A physical input record is read with the equivalent of `fgets(..., 256, ...)`:
  at most 255 bytes are consumed per iteration.  An ordinary newline-terminated
  line therefore gives one record; an overlong line is processed as successive
  255-byte chunks.  A 300-`A` probe produced two `ERR LEN` lines.  The Python
  implementation keeps this boundary with `readline(255)`.
* Empty records produce no output.  A record is stripped at both ends using the
  C-locale whitespace set (space, tab, LF, VT, FF, and CR).  `ABCD`, ` ABCD `,
  `\tABCD\t`, and `ABCD\r\n` all produced the same output (`AE ABCD N3`),
  while an all-whitespace line produced nothing.  This is therefore trimming,
  not an output normalization of leading spaces.
* After trimming, the normalized length must be **4 through 16 inclusive**.
  `AA` and `AAA` produced `ERR LEN`; 4, 16, and 15-character `A` codes were
  accepted; 17 characters produced `ERR LEN`.
* ASCII lower-case letters are uppercased.  `abc1` and `ABC1` produce the same
  result, and all alphabetic positions are normalized this way.  Other bytes
  are not transliterated.
* The first normalized character must be an ASCII letter `A` through `Z`.
  `1ABC`, `0ABC`, `_ABC`, and `-ABC` all produced `ERR FIRST`.  The first
  character is checked before the rest of the alphabet, so an invalid first
  character plus an invalid interior character still reports `ERR FIRST`.
* Every character after the first must be an ASCII digit `0` through `9` or
  ASCII letter `A` through `Z`.  Interior punctuation and spaces (for example
  `A!BC`, `A-12`, and `A 12`) produced `ERR CHAR`.  Lowercase letters are
  accepted because they are uppercased first.  The complete accepted alphabet
  is consequently `A-Z0-9`, with the additional first-character restriction
  that the first position is `A-Z`.
* Validation precedence is length first, then first-character, then interior
  character.  This follows both targeted probes and the branches associated
  with the observed `ERR LEN`, `ERR FIRST`, and `ERR CHAR` strings in the ELF.
  The only invalid output lines observed are exactly those three reason codes.

An embedded NUL is treated as the end of the C string (the original uses
`strlen` after `fgets`); `reimpl.py` preserves that observable behavior while
still consuming the whole input chunk.

## Prefix and output format

A valid line is exactly:

```
%c%c %s %c%c\n
```

The first space-separated field is a two-character prefix, followed by one
space, the normalized code, one space, and a two-character check value.  There
are no extra spaces.  Invalid lines are exactly `ERR LEN\n`, `ERR FIRST\n`, or
`ERR CHAR\n`.  Empty lines produce no output at all.  Probes of every initial
letter and lengths 4 through 16 established these prefix rules:

* first prefix character is `A` for initial letters `A` through `M`, and `B`
  for `N` through `Z`;
* second prefix character is `E` for an even normalized length and `O` for an
  odd normalized length.

Thus, for example, `ABCD` -> `AE ABCD N3`, `AAAAA` -> `AO AAAAA TH`,
`NBCD` -> `BE NBCD PT`, and `ZBCD` -> `BE ZBCD RY`.  The normalized body is
unchanged apart from uppercasing.

## Check-value algorithm

The check alphabet is the 36-character string:

```
0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ
```

The lookup table has **16 entries**, confirmed by the repeating `i & 15`
indexing visible in the disassembly and by checks on codes longer than 16
being unavailable due to validation.  In zero-based table order the entries
are:

```
[7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33]
```

For normalized characters `c[i]`, with `i` zero-based and position
`p=i+1`, convert `0`-`9` to 0-9 and `A`-`Z` to 10-35.  Start `total` at 23,
then add:

```
total += value(c[i]) * (i + 1) * table[i mod 16]
```

The check modulus is **1296** (`36 * 36`).  Let `r = total % 1296`; format
exactly two base-36 characters as `alphabet[r // 36]` followed by
`alphabet[r % 36]`.  This reproduces the observed values `ABCD -> N3`,
`ABC1 -> KF`, `ABCDEF -> TZ`, `ZZZZ -> LX`, and `ABCDEFGHIJKLMNOP -> GZ`.
The table, initial 23, one-based position multiplier, cyclic table index,
**1296** modulus, and two-character base-36 formatting are all implemented
literally in `reimpl.py`.

## Evidence boundary

The accepted/rejected probe set covered every ASCII punctuation character in
first and interior positions, all 26 initial letters, lengths at both bounds
and outside them, case normalization, whitespace trimming, empty input,
multiple records, and long records.  The weighted formula was then checked
against varied digit/letter codes and exact output bytes from the target.  The
implementation does not assume that only those visible examples will occur;
it processes a stream until EOF and preserves input order.
