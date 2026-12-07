# EFK1 format (versions 1 and 2)

This is a little-endian binary format.  The decoder is intentionally driven by
its directory entries rather than by the sample offsets.  All offsets below
are byte offsets from the start of the file unless marked **decompressed**.
Lengths exclude the field itself and exclude alignment padding.

## Evidence and confidence

The paired samples `input/s1.efk`/`input/s1.json` and
`input/s2.efk`/`input/s2.json` are the confirmation corpus.  `s3.efk` and
`s4.efk` are independent edge samples (one has no tools; one is version 2).
The paired coordinates and tool diameters were used as known values; the
unpaired samples confirm an empty tool table, a one-record path, UTF-8 and
version-2 flute values.  All numeric interpretations below reproduce both
paired JSON files and the independently supplied samples.  Confidence is
high for observed fields; padding is confirmed by the zero gaps needed to
reach the next 4-byte-aligned section offset.

## File-level layout

| Offset / extent | Type | Meaning | Confirmation |
|---|---|---|---|
| 0..3 | 4 bytes | Magic `45 46 4b 31` (`EFK1`) | Identical prefix in all four files; rejection of a changed prefix is an input-integrity check. |
| 4..5 | `uint16` LE | Format version, `1` or `2` | `s1,s3` are 1; `s2,s4` are 2 and the paired outputs report the same values. |
| 6..7 | `uint16` LE | Header/directory length | Always 52; it equals `16 + section_count*12`. |
| 8..11 | `uint32` LE | Number of section-directory records | Always 3; entries are metadata, tools and path. |
| 12..15 | `uint32` LE | Header flags: 0 in v1, 1 in v2 | The only header difference between corresponding version families is this v2 flag (`s1,s3 = 0`; `s2,s4 = 1`). |
| 16 onward | 12-byte table records | Section directory (see below) | Three records in every sample; their offsets/lengths exactly partition the observed payload, apart from alignment gaps. |
| after last section to next section | zero bytes | Alignment padding to a 4-byte section start | `s1` has one byte after its 19-byte tool section; `s4` has three bytes after its 17-byte tool section. `s2,s3` need no gap. Padding is included in the outer CRC. |
| final 4 bytes | `uint32` LE | Outer CRC32 of every preceding byte | `zlib.crc32(file[:-4])` equals the trailer in all four samples. |

The decoder accepts directory entries in any order, checks bounds and overlap,
and finds the three sections by type instead of assuming fixed offsets.  Any
directory gaps are covered by the CRC; section payloads themselves have no
record padding.  An implementation should treat nonzero or unexpected bytes
inside a described section as an error.

## Section directory record

Each record is 12 bytes:

| Relative offset | Type | Meaning | Confirmation |
|---|---|---|---|
| +0..3 | `uint32` LE | Section type: 1 metadata, 2 tools, 3 path | Values and boundaries match all samples. |
| +4..7 | `uint32` LE | Absolute section offset | Applying these values gives metadata at 52, then tools and path at the sample-specific offsets. |
| +8..11 | `uint32` LE | Section byte length | `offset + length` lands exactly at the next aligned section or at the compressed path end. |

The directory is followed by any header extension/padding up to the declared
header length.  No such extension is present in the supplied corpus.

## Section 1: metadata table

The section is a sequence of UTF-8 length-prefixed key/value pairs:

| Relative offset | Type | Meaning | Confirmation |
|---|---|---|---|
| 0..1 | `uint16` LE | Number of metadata entries | `2` in every sample. |
| then, per entry | `uint16` LE | Key byte length | `08` for `job_name`, `07` for `machine` in every sample. |
| then | `bytes[length]` | UTF-8 key | Decodes to `job_name` and `machine`; UTF-8 `Ø` in s2 confirms byte length rather than character count. |
| then | `uint16` LE | Value byte length | Lengths reproduce `Bracket A`, `Pump Ø2`, `Hidden sample`, etc. |
| then | `bytes[length]` | UTF-8 value | Reproduces the paired metadata exactly, including `Pump Ø2`. |

There is no terminator and no per-entry padding.  A zero entry count is a
valid empty metadata object.

## Section 2: tool table

| Relative offset | Type | Meaning | Confirmation |
|---|---|---|---|
| 0..3 | `uint32` LE | Number of tool records | `1`, `2`, `0`, `1` in s1..s4; s3 therefore confirms an empty list. |
| per record +0..1 | `uint16` LE | Tool id | Values 7, 2, 19 and 11 match the examples/independent sample. |
| per record +2..5 | `uint32` LE | Diameter in micrometres; divide by 1000 for mm | 6250 -> 6.25, 3175 -> 3.175, 1000 -> 1.0, and 2000 -> 2.0. |
| per record +6..7 | `uint16` LE | Name byte length | Lengths 7, 9, 5 and 4 match the UTF-8 byte strings. |
| per record +8.. | `bytes[length]` | UTF-8 tool name | Reproduces `rougher`, `Ø finish`, `micro`, `slot`; s2 confirms byte length for `Ø`. |
| version 2, immediately after name | `uint8` | Flute count | s2 gives 4 and 2; s4 gives 3. |
| version 1 | absent | No flute field; decoder emits schema value `flutes: 0` | v1 record lengths end immediately after the name (s1), while v2 records are one byte longer. |

There is no terminator or record padding.  A v1 empty table is exactly the
4-byte count (`s3`).

## Section 3: compressed toolpath

The entire section is one **zlib** stream (the samples begin `78 da`).  The
outer CRC covers the compressed bytes, while the following fields are in the
zlib-decompressed stream:

| Decompressed offset | Type | Meaning | Confirmation |
|---|---|---|---|
| 0..3 | `uint32` LE | Number of path records | 3 in s1/s2, 1 in s3, 0 in s4. |
| each record +0 | `uint8` | Operation: 0 rapid, 1 feed, 2 arc clockwise, 3 arc counter-clockwise | The paired sequences map exactly to rapid/feed/arc_cw and rapid/feed/arc_ccw. |
| each record +1..4 | signed `int32` LE | X delta in micrometres | s1 deltas 0, 10125, 2375 accumulate to 0, 10.125, 12.5 mm. |
| each record +5..8 | signed `int32` LE | Y delta in micrometres | s1 deltas 0, -2500, 2500 accumulate to 0, -2.5, 0 mm. |
| each record +9..12 | signed `int32` LE | Z delta in micrometres | s1 deltas 5000, -3750, 0 accumulate to 5, 1.25, 1.25 mm. |
| arc only, +13..16 | signed `int32` LE | I arc parameter in micrometres (not accumulated) | s1 `1200` -> `i:1.2`; s2 `-2250` -> `i:-2.25`. |
| arc only, +17..20 | signed `int32` LE | J arc parameter in micrometres (not accumulated) | s2 `1250` -> `j:1.25`; s1 zero confirms explicit zero. |

The path uses **delta encoding** for the absolute X/Y/Z coordinates: start at
(0,0,0), add each signed delta, then divide by 1000 to produce millimetres
and round to three decimals.  I/J are present only in arc records and are
literal signed values; the JSON schema keeps `i` and `j` on every emitted
record, using zero for non-arcs.  A record is therefore 13 bytes for rapid or
feed and 21 bytes for an arc; this explains the 51-byte decompressed streams
in s1 and s2 (`4 + 13 + 13 + 21`).

## Integrity and errors

The trailer is CRC-32 in little-endian form.  CRC is checked before decoding;
a wrong CRC, unsupported version, invalid directory/bounds, invalid UTF-8,
truncated record, unknown operation, malformed zlib stream or unexpected
section bytes is rejected.  Successful output is one UTF-8 JSON object with
only `version`, `meta`, `tools` and `path` at top level.
