# EFK1 file format (decoded by `decode.py`)

All integer fields are little-endian. Offsets below are byte offsets from the
start of the file unless a field is explicitly described as relative to a
section. A file is a complete container ending in a 4-byte CRC32 trailer.
The implementation rejects bounds errors, non-zero alignment padding, invalid
UTF-8, unknown operations, bad zlib streams, and checksum failures.

## File-level layout

| Offset | Size | Type | Field | Evidence / confirmation |
|---:|---:|---|---|---|
| `0x00` | 4 | bytes | magic, `45 46 4b 31` (`EFK1`) | Identical prefix in all four supplied files; rejecting a changed prefix is a format-level check. |
| `0x04` | 2 | uint16 | version (`1` or `2`) | `01 00` in s1/s3 and `02 00` in s2/s4; it agrees with the supplied JSON for s1/s2 and with the version-specific tool layout. |
| `0x06` | 2 | uint16 | header size (`52`, `0x34`) | All samples point their first section at `0x34`; the value is `34 00`. The decoder uses the declared size for the header/section gap rather than a sample-specific section offset. |
| `0x08` | 4 | uint32 | section count (`3`) | `03 00 00 00` in every sample; the three entries are metadata, tools, and path. |
| `0x0c` | 4 | uint32 bit flags | header flags | Version 1 has `0`; version 2 has `1`. Thus bit 0 is the additional version-2 header flag; the decoder requires it iff version is 2. |
| `0x10` | 4 | uint32 | reserved/format marker (`1` in corpus) | `01 00 00 00` in all samples. It is parsed as part of the header but is not emitted because no sample varies it or assigns it a semantic value. |
| `0x14` | 4 | uint32 | metadata section offset | `0x34` in every sample, immediately after the header. |
| `0x18` | 4 | uint32 | metadata section length | 44, 43, 48, 48 for s1 through s4. Each length ends exactly at the next section after any alignment gap. |
| `0x1c` | 4 | uint32 | metadata section kind (`2`) | `02 00 00 00` in every sample; the metadata contents at the referenced offset parse as the key/value table below. |
| `0x20` | 4 | uint32 | tools section offset | 96, 96, 100, 100. These values locate the tool count after the metadata section and its optional padding. |
| `0x24` | 4 | uint32 | tools section length | 19, 36, 4, 17. The lengths exactly contain each version's tool table, including the empty table in s3. |
| `0x28` | 4 | uint32 | tools section kind (`3`) | `03 00 00 00` in every sample; the referenced contents parse as the tool table below. |
| `0x2c` | 4 | uint32 | path section offset | 116, 132, 104, 120. These are the starts of the `78 da` zlib streams. |
| `0x30` | 4 | uint32 | path section length | 42, 51, 25, 12. Each length ends immediately before the file-level CRC32 trailer. The path is the third (implicit) section, so its descriptor has no separate kind word. |

The two explicit kind words identify metadata and tools as kinds 2 and 3;
the third section is identified by its position as the path section. This is
why the 52-byte header has two 12-byte descriptors followed by an 8-byte path
descriptor.

### Alignment padding

A gap between the end of one declared section and the next declared offset is
zero-filled padding and is **not** included in either section length. Offsets
are 4-byte aligned. The corpus demonstrates all relevant cases: s1 has one
padding byte between tools and path; s2 has one between metadata and tools; s4
has three between tools and path; s3 has no gaps. The decoder checks that every
such gap is all zero. There is no padding between the path section and its
trailer.

## Metadata section

The metadata section starts at its header offset and has no internal padding.
It is a UTF-8 key/value table:

| Relative field | Size | Type | Field | Evidence / confirmation |
|---:|---:|---|---|---|
| `0x00` | 2 | uint16 | entry count | `2` in all supplied metadata sections; it equals the observed `job_name` and `machine` pairs. |
| then, repeated count times | 2 | uint16 | key byte length | s1 begins with `08 00` for `job_name`; s2's UTF-8 job name has a byte length that includes `Ø`. |
| then | key length | bytes | key UTF-8 | The bytes decode to `job_name` and `machine` in all four files. |
| then | 2 | uint16 | value byte length | s1 has `09 00` for `Bracket A` and `0a 00` for `Legacy CNC`; lengths are byte counts, not character counts. |
| then | value length | bytes | value UTF-8 | s2 contains `Pump Ø2` as UTF-8 (`c3 98`); s3/s4 provide independent hidden metadata values. |

The decoder exposes these pairs as `meta`. It requires the section to be
consumed exactly after the final value and rejects duplicate keys.

## Tools section

The tools section starts at its header offset. The first field is an unsigned
32-bit record count. Each record is packed (there is no per-record padding):

| Relative field | Size v1 | Size v2 | Type | Field | Evidence / confirmation |
|---:|---:|---:|---|---|---|
| `0x00` | 4 | 4 | uint32 | tool count (section field) | s3 is exactly `00 00 00 00` and decodes to an empty list; s1/s2/s4 counts are 1, 2, and 1. |
| record +`0x00` | 2 | 2 | uint16 | tool id | s1's bytes decode as id 7, s2 as ids 2 and 19, and s4 as id 11. |
| record +`0x02` | 4 | 4 | uint32 | diameter in thousandths of a millimetre | `6a 18 00 00` = 6250 in s1 -> 6.250 mm; s2 values 3175 and 1000 -> 3.175 and 1.000 mm; s4 is 2000 -> 2.000 mm. |
| record +`0x06` | 2 | 2 | uint16 | name byte length | The lengths select `rougher`, `Ø finish`, `micro`, and `slot` exactly, including the two-byte UTF-8 `Ø`. |
| record +`0x08` | name length | name length | bytes | tool name UTF-8 | Names decode strictly as UTF-8 and are followed immediately by the v2 field (or the next record). |
| after name | — | 1 | uint8 | flutes | This byte is absent from v1 (s1's 19-byte table proves the v1 size); it is present in v2: 4 and 2 for s2, 3 for s4. v1 emits the required schema value `0`. |

The tool record size is therefore `8 + name_length` bytes in version 1 and
`9 + name_length` bytes in version 2, in addition to the 4-byte count at the
start of the section. The decoder requires exact section consumption.

## Path section and trailer

The path section is a complete **zlib** stream (the samples use zlib header
bytes `78 da`). Its decompressed payload begins with the following:

| Relative field | Size | Type | Field | Evidence / confirmation |
|---:|---:|---|---|---|
| `0x00` | 4 | uint32 | point count | s1/s2 decompress to count 3, s3 to count 1, and s4 to count 0. The declared count is used, not a fixed sample length. |
| each point | 1 | uint8 | operation | `0=rapid`, `1=feed`, `2=arc_cw`, `3=arc_ccw`. s1's sequence is 0,1,2 and s2's is 0,1,3, matching the visible JSON. |
| after operation | 4 | int32 | delta X, in thousandths of a millimetre | s1 point 2 has `8d 27 00 00` = +10125, producing x=10.125 from zero; s2 starts with -1000, producing x=-1.000. |
| then | 4 | int32 | delta Y, in thousandths of a millimetre | s1 point 2 has -2500, producing y=-2.500; s2 point 3 has +2500, producing y=7.000. |
| then | 4 | int32 | delta Z, in thousandths of a millimetre | s1 starts with +5000 and then -3750, producing z=5.000 then 1.250; negative values in s2/s3 confirm signed arithmetic. |
| arcs only | 4 | int32 | delta I, in thousandths of a millimetre | s1's arc has +1200 -> i=1.200; s2's arc has -2250 -> i=-2.250. |
| arcs only | 4 | int32 | delta J, in thousandths of a millimetre | s2's arc has +1250 -> j=1.250; s1's zero proves the field is still present for arcs. |
| file end -4 | 4 | uint32 | CRC32 of every preceding byte | Calculated with standard CRC32 over the complete file excluding these four bytes. It matches trailers `3d 72 fd fc` (s1), `1f 2d bf 1a` (s2), `fb 59 f3 bf` (s3), and `34 d9 39 fd` (s4), interpreted little-endian. |

X/Y/Z deltas accumulate from an initial absolute origin of `(0,0,0)`.
Arc I/J deltas accumulate from an initial `(0,0)` as well; non-arc records
have no I/J bytes and retain the current I/J values. Values are converted
from thousandths of a millimetre and rounded to 3 decimals in the JSON.
Every emitted path object retains both `i` and `j`, using zero for a path that
has not supplied an arc offset.

The decompressed point record is 13 bytes for rapid/feed and 21 bytes for an
arc. For example, s1's decompressed 51 bytes are 4 count bytes plus
13 + 13 + 21 bytes, exactly confirming the operation-dependent record shape.
This also explains how the decoder handles large paths: it loops over the
stored count rather than assuming the three-point examples.

## Output mapping

A successful decode emits exactly these top-level fields and no others:

```json
{"version": 1, "meta": {}, "tools": [], "path": []}
```

`version` is the header version; `meta` is the UTF-8 table; `tools` contains
`id`, `diameter_mm`, `name`, and `flutes`; and `path` contains `op`, absolute
rounded `x`, `y`, `z`, `i`, and `j`. JSON is written as UTF-8 to stdout. A
truncated/corrupt file, including a wrong CRC32, produces a diagnostic on
stderr and exit code 3, with no decoded JSON on stdout.
