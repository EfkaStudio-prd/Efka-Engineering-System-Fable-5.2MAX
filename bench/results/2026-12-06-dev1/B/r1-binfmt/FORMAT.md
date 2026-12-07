# EFK1 format

All integer fields are little-endian.  The file is an `EFK1` container with a
header, three length-delimited sections, and a four-byte CRC32 trailer.  Section
offsets and lengths are file-relative, so no payload is located by a fixed
sample offset.

## File-level fields

| Offset | Type | Field | Meaning and confirmation |
|---|---|---|---|
| `0x00` | 4 bytes | magic | The literal bytes `45 46 4b 31` (`EFK1`).  They are identical in all four samples. |
| `0x04` | `u16` | version | `1` in s1/s3 and `2` in s2/s4.  The version selects the tool-record variant. |
| `0x06` | `u16` | header size | Number of bytes occupied by the header and descriptor table.  It is `0x34` (52) in every supplied sample. |
| `0x08` | `u32` | section count | Number of section descriptors.  It is `3` in every supplied sample. |
| `0x0c` | `u32` | flags | `0` for version 1 and `1` for version 2 in the samples.  Bit 0 is the version-2 additional-header flag. |
| `0x10 + 12*n` | `u32` | section type | Descriptor `n`'s type: `1` metadata, `2` tools, `3` path. |
| `0x14 + 12*n` | `u32` | section offset | Absolute file offset of descriptor `n`'s section. |
| `0x18 + 12*n` | `u32` | section length | Compressed/on-disk byte length of descriptor `n`'s section. |
| EOF-4 | `u32` | CRC32 | CRC-32 (the standard `zlib.crc32` polynomial/initialization) over every byte from offset `0` through EOF-5, stored little-endian.  Recalculation gives the stored values for all four samples, including s1 `0xfcfd723d` and s2 `0x1abf2d1f`. |

With three descriptors, descriptor entries occupy offsets `0x10..0x33` and
`header_size` is `0x34`.  The descriptor table, rather than hard-coded sample
offsets, determines where each section begins.  The sections have no required
ordering beyond their type identifiers; the decoder validates their ranges and
rejects overlap.

There are **no padding fields or alignment bytes** in the supplied format.
Each section length ends exactly after its last field, and each next section
starts at the next indicated offset.  For example, s1's metadata ends at byte
95, its tools section occupies bytes 96--114, and its zlib stream starts at
byte 116; s2 also demonstrates that a section may end on an odd offset.
Unexpected bytes left over inside a section are not treated as padding.

## Section 1: metadata

The section starts at its descriptor's `offset` and ends at `offset + length`.
All lengths below are byte lengths; strings are UTF-8 and have no NUL
terminator.

| Offset within section | Type | Field |
|---|---|---|
| `+0` | `u16` | metadata entry count |
| repeated | `u16` | key byte length |
| repeated | bytes | key (`key_length` bytes, UTF-8) |
| repeated | `u16` | value byte length |
| repeated | bytes | value (`value_length` bytes, UTF-8) |

The count is `2` in every supplied sample.  The first key/value pair is
`job_name`; the second is `machine`.  s2 confirms that lengths count UTF-8
bytes rather than characters: `Pump Ø2` has length 8 (`c3 98` counts as two
bytes).

## Section 2: tools

The section starts at its descriptor's `offset` and ends at
`offset + length`.  The section itself is not compressed.

| Offset within section/record | Type | Field |
|---|---|---|
| `+0` | `u32` | tool count |
| record `+0` | `u16` | tool id |
| record `+2` | `u32` | cutter diameter in micrometres; divide by 1000 for mm |
| record `+6` | `u16` | tool-name byte length |
| record `+8` | bytes | tool name (`name_length` UTF-8 bytes) |
| version 2, after name | `u8` | flute count |

Records are back-to-back with no record padding.  Version 1 has no flute byte;
the decoded schema supplies `flutes: 0`.  Version 2 has the additional one-byte
field in every record, enabled by header flag bit 0.  This is confirmed by s2:
its first record ends with flute count `04` and its second with `02`; s4's only
record ends with `03`.  The count/record lengths independently explain s1's
19-byte one-tool section (no flute field) and s2's 36-byte two-tool section
(with one-byte flute fields).  The diameter values `0x186a` in s1 and
`0x0c67` in s2 decode to 6.250 mm and 3.175 mm, respectively.

## Section 3: path

The section bytes are one **zlib** stream.  Inflate the complete section; the
inflated body has this layout:

| Offset within inflated body/record | Type | Field |
|---|---|---|
| `+0` | `u32` | point count |
| record `+0` | `u8` | operation: `0` rapid, `1` feed, `2` arc clockwise, `3` arc counter-clockwise |
| record `+1` | `i32` | X delta, micrometres |
| record `+5` | `i32` | Y delta, micrometres |
| record `+9` | `i32` | Z delta, micrometres |
| arc record `+13` | `i32` | I arc offset, micrometres (not cumulative) |
| arc record `+17` | `i32` | J arc offset, micrometres (not cumulative) |

For every record, add the X/Y/Z deltas to the preceding absolute position, then
divide by 1000 to obtain millimetres and round to three decimal places.  Arc
records are 21 bytes including the opcode; non-arc records are 13 bytes.
I/J are present only for arcs and are direct signed values; non-arcs emit zero
for both schema keys.  The schema retains `i` and `j` on every output point.

The delta interpretation is confirmed by s1: its first point has Z delta
`5000` (5 mm), its second has X delta `10125`, Y delta `-2500`, and Z delta
`-3750`, producing `(10.125, -2.5, 1.25)`.  Its arc then has XYZ deltas
`(2375, 2500, 0)` and I `1200`, producing `(12.5, 0, 1.25)` and `i=1.2`.
s2 independently confirms negative coordinates and arc counter-clockwise
opcode `3`.  s3 confirms a one-point path; s4 confirms a zero-point path.

## Validation and output units

A valid decode requires the magic, supported version, version-appropriate flag,
all three unique section types, in-range non-overlapping sections, valid UTF-8,
complete records, a valid zlib stream, and a matching CRC32.  Diameter and all
path quantities are converted from micrometres to millimetres.  The decoder
emits exactly the required top-level keys `version`, `meta`, `tools`, and
`path`; failures are reported on stderr with exit code 3.
