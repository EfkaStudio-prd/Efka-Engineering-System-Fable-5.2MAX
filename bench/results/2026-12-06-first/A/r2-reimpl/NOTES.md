# Workshop label-code reimplementation notes

## Scope and method

The supplied stripped ELF is x86-64 and the host reports `x86_64`.  I used
chosen stdin probes for observable behavior and static disassembly/rodata
inspection for the arithmetic and constants.  `reimpl.py` is clean-room code:
it reads stdin and does not execute, import, or open the reference executable.

The observations below distinguish what was directly seen from the resulting
rule.  Runtime probes used exact output bytes, including the final newline.

## Input handling and validation

| Rule | Observation | Conclusion / implementation |
|---|---|---|
| Physical lines | An empty input line produced no output; a final line without a newline was still processed. | Skip records that are empty after trimming; process through EOF. |
| Trimming | Probes with spaces, tabs, and a newline around a valid code produced the same result as the unpadded code. Static control flow calls the C `isspace` table from both ends. | Trim ASCII C-locale whitespace (`space`, tab, LF, VT, FF, CR) from both ends. |
| Case normalization | `abcd` produced `AE ABCD N3`; `a000` produced `AE A000 2L`. | Convert ASCII `a`-`z` to uppercase before all validation and calculation. |
| Length lower bound | One-, two- and three-character inputs (`A`, `AA`, `AAA`) produced `ERR LEN`; `AAAA` was accepted. | After trimming, allowed byte length starts at 4. |
| Length upper bound | `A` followed by 12 zeros (length 13) and by 15 zeros (length 16) were accepted; length 17 was `ERR LEN`. | Allowed byte length is **4 through 16 inclusive**. |
| First character | `1AAA`, `0AAA`, `9AAA`, `!AAA`, `-AAA`, `_AAA`, `0000`, and `9999` produced `ERR FIRST`. | The normalized first byte must be ASCII `A` through `Z`; digits and punctuation are not permitted there. This rule wins over an interior-character error. |
| Alphabet | `A0AA`, `A9AA`, `A0000`, and alphabetic codes were accepted. `A!AA`, `A-AA`, `A_AA`, `A AA`, and `A#AA` produced `ERR CHAR`. Non-ASCII probes such as `AÄAA` and `AéAA` produced `ERR CHAR`. | After the first-character check, every byte must be ASCII uppercase `A`-`Z` or digit `0`-`9`. |
| Invalid reason precedence | A valid-length code beginning with a digit/punctuation returned `ERR FIRST`; valid-length code with a valid first byte and bad interior returned `ERR CHAR`; out-of-range lengths returned `ERR LEN`. | Emit exactly one of `ERR LEN`, `ERR FIRST`, or `ERR CHAR`, with that precedence. |
| Output spelling | Accepted outputs had the exact shape `XX CODE YY\n`; rejected outputs were exactly `ERR LEN\n`, `ERR FIRST\n`, or `ERR CHAR\n`. | Preserve one ASCII space around the normalized code and one LF after every emitted result; write no diagnostics. |

The executable uses a 256-byte `fgets` buffer.  The implementation reads at
most 255 bytes per physical read as well, so it retains the same behavior even
for an overlong line (which is then seen as multiple input chunks).

## Prefix rule

Runtime probes over every first letter `A` through `Z` and lengths 4 through
16 established two independent classes:

* First prefix character is `A` for `A`–`M` and `B` for `N`–`Z`.
* Second prefix character is `E` for even length and `O` for odd length.

Thus the four prefix classes are `AE` (A–M/even), `AO` (A–M/odd), `BE`
(N–Z/even), and `BO` (N–Z/odd).  For example, `AAAA` -> `AE AAAA BV`,
`A0000` -> `AO A0000 2L`, `N000` -> `BE N000 54`, and `P000000` ->
`BO P000000 5I`.  Lowercase is normalized before applying both class tests.

## Check-value algorithm

Static disassembly identifies the following lookup table in read-only data;
its **lookup-table length is 16**:

```
[7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33]
```

The character alphabet used by the formatter is the 36-byte string
`0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`.  For normalized code bytes `c`:

1. Map `0`–`9` to 0–9 and `A`–`Z` to 10–35 (base 36).
2. Start `total` at 23.
3. For one-based position `p`, add `value(c) * p * table[(p-1) mod 16]`.
4. Reduce with check **modulus 1296**: `remainder = total % 1296`.
5. Emit two base-36 characters: alphabet[`remainder // 36`] followed by
   alphabet[`remainder % 36`].  Since 1296 = 36², this is always exactly two
   characters, including a leading `0` when needed.

Observed confirmations include:

| Normalized input | Observed output check | Formula total | Formula result |
|---|---:|---:|---:|
| `AAAA` | `BV` | 1723 | `BV` |
| `A0000` | `2L` | 93 | `2L` |
| `ABCDEF` | `TZ` | 4967 | `TZ` |
| `ABCDEFG` | `9J` | 5527 | `9J` |
| `A0AA` | `1B` | 1343 | `1B` |
| `X123456` | `DE` | 1778 | `DE` |
| `Z999999` | `X7` | 3787 | `X7` |

The modulus is also independently visible in the compiler-generated
constant-multiply/remainder sequence: it subtracts a quotient times 1296;
the direct 1296 remainder reproduces all probes.  The table, initial value,
position weighting and 36-character formatter reproduce the observed values
across lengths 4–16 and varied letters/digits.

## Accepted and rejected probe coverage

Accepted probes covered lowercase and surrounding whitespace (` abc ` with a
valid-length body), lengths 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 and
16, digits mixed with letters, both first-letter classes, all four prefix
classes, and codes with no final newline.  Rejected probes covered empty and
short lines, length 17, invalid first digits/punctuation, invalid interior
punctuation/whitespace, and non-ASCII bytes.  The implementation handles a
stream record-by-record and keeps output order through EOF.
