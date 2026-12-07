# EFK1 format

The decoder reads little-endian EFK files.  All offsets below are byte offsets
from the beginning of the file; all lengths are byte lengths.  The format has a
fixed 20-byte header prefix, followed by a section table whose size is derived
from its section count, and a four-byte trailer.  The supplied files confirm
this layout for both versions 1 and 2.

## File header

| Offset | Type | Field | Meaning / confirmation |
|---:|---|---|---|
| `0x00` | 4 bytes | magic | ASCII `EFK1` (hex `45 46 4b 31`). It is identical in all four samples. |
| `0x04` | `uint16` LE | version | `1` in s1/s3 and `2` in s2/s4; it selects the version-specific tool layout. |
| `0x06` | `uint16` LE | header_size | `52` (`0x34`) in every sample. The value is also derivable as `20 + 8 + 12*(section_count-1)`, rather than being assumed as a decoder offset. |
| `0x08` | `uint32` LE | section_count | `3`: metadata, tools, and path. |
| `0x0c` | `uint32` LE | flags | Version 1 has `0`; version 2 has `1`. This is the additional version-2 header flag. |
| `0x10` | `uint32` LE | units/format marker | `1` in every sample. The samples use integer micrometres for numeric geometry, converted to millimetres by the decoder. |

The header prefix is followed by the section table.  The first section is
implicitly section ID 1 (metadata):

| Offset | Type | Field | Meaning / confirmation |
|---:|---|---|---|
| `0x14` | `uint32` LE | metadata_offset | `52` in all samples, immediately after the table. |
| `0x18` | `uint32` LE | metadata_length | `44`, `43`, `48`, `48` in s1 through s4. These values land exactly at the next section offsets. |
| `0x1c` onward, for each remaining section | `uint32` LE + `uint32` LE + `uint32` LE | section_id, section_offset, section_length | Section 2 is tools and section 3 is path. In the samples these are `(2,96,19)`, `(3,116,42)` for s1; `(2,96,36)`, `(3,132,51)` for s2; `(2,100,4)`, `(3,104,25)` for s3; and `(2,100,17)`, `(3,120,12)` for s4. |

Thus the table occupies `20 + 8 + 12*(section_count-1)` bytes.  Bytes
between adjacent sections are alignment padding, not part of a record: s1 has
one zero byte before its path, and s4 has three zero bytes before its path.
The decoder obtains sections from the table, checks bounds and overlap, and
does not rely on those sample padding positions.

## Metadata section (section ID 1)

The metadata section is a sequence of UTF-8 key/value entries:

| Relative field | Type | Meaning / confirmation |
|---:|---|---|
| `0x00` | `uint16` LE | entry_count. It is `2` in every supplied file. |
| per entry | `uint16` LE | key byte length |
| next `key_length` bytes | UTF-8 bytes | key string, not NUL-terminated |
| next `uint16` LE | value byte length |
| next `value_length` bytes | UTF-8 bytes | value string, not NUL-terminated |

For example, the bytes at the metadata start are `02 00 08 00` followed by
`job_name`; the next length is `09 00` in s1.  The second key is `machine`.
The non-ASCII `Ø` in s2 confirms that lengths count UTF-8 bytes rather than
Unicode characters, and that values are decoded as UTF-8.  The section ends
immediately after the final value.  The decoder emits these pairs as `meta`.

## Tools section (section ID 2)

The section begins with:

| Relative field | Type | Meaning / confirmation |
|---:|---|---|
| `0x00` | `uint32` LE | tool_count. s3 has `0`, confirming an empty tool table. |

Each tool record then contains:

| Relative field | Type | Meaning / confirmation |
|---:|---|---|
| `+0` | `uint16` LE | tool `id`; e.g. s1 is `7`, s2 records are `2` and `19`. |
| `+2` | `uint32` LE | diameter in micrometres; `6250` becomes `6.25` mm in s1, `3175` becomes `3.175` mm in s2. |
| `+6` | `uint16` LE | name byte length |
| `+8` | UTF-8 bytes | name, exactly the preceding length and not NUL-terminated; s2's `Ø finish` confirms byte lengths and UTF-8. |
| after name, version 1 only | none | No flutes field. The emitted schema uses `flutes: 0`; s1 confirms this default. |
| after name, version 2 only | `uint8` | flutes; s2 has `4` and `2`, and s4 has `3`. This is the additional field in every version-2 tool record. |

There is no record padding.  The section must end after the last record.
Diameters and the emitted flutes/IDs are numeric; diameters are converted to
millimetres and rounded to three decimal places.

## Path section (section ID 3)

The entire section is a zlib stream.  Every supplied path starts with zlib
header bytes `78 da`, and zlib decompression yields the records described
below.  The compressed stream's own zlib checksum is also checked by the
standard-library zlib decoder.

| Decompressed relative field | Type | Meaning / confirmation |
|---:|---|---|
| `0x00` | `uint32` LE | point_count. Values are 3 (s1/s2), 1 (s3), and 0 (s4). |
| each record `+0` | `uint8` | operation: `0=rapid`, `1=feed`, `2=arc_cw`, `3=arc_ccw`. s1 exercises 0/1/2; s2 exercises 0/1/3. |
| each record `+1` | `int32` LE | delta X in micrometres |
| each record `+5` | `int32` LE | delta Y in micrometres |
| each record `+9` | `int32` LE | delta Z in micrometres |
| arc record `+13` | `int32` LE | I offset in micrometres |
| arc record `+17` | `int32` LE | J offset in micrometres |

For non-arc records the size is 13 bytes; arc records are 21 bytes.  X, Y,
and Z are cumulative delta-encoded coordinates.  For example, s1's first
record contains deltas `(0,0,5000)`, the second `(10125,-2500,-3750)`, and
the third `(2375,2500,0)`; cumulative conversion gives `(0,0,5)`,
`(10.125,-2.5,1.25)`, and `(12.5,0,1.25)` mm exactly as the supplied JSON.
The arc I/J values are signed micrometre offsets on that record; s1's final
pair `(1200,0)` gives `(1.2,0)` mm, and s2's `(−2250,1250)` gives
`(−2.25,1.25)` mm.  Negative values in s2/s3 confirm signed little-endian
fields.  All five emitted coordinates are retained on every point (non-arcs
use I=J=0) and rounded to three decimals.

The decompressed data must contain exactly the declared number of complete
records and no trailing bytes.  This permits long paths (the implementation
iterates records and does not impose a sample-sized limit).

## Trailer and integrity

| Offset | Type | Field | Meaning / confirmation |
|---:|---|---|---|
| `file_length-4` | `uint32` LE | CRC32 | Standard CRC-32 (`zlib.crc32`) of every preceding file byte, including the header, section table, section contents, and any padding. Recomputing it gives the stored values `0xfcfd723d`, `0x1abf2d1f`, `0xbff359fb`, and `0xfd39d934` for s1 through s4. |

The trailer is outside all three section lengths.  A checksum mismatch, bad
magic/version/table, invalid UTF-8, malformed records, invalid zlib stream,
or truncation is reported on stderr and exits with status 3; successful stdout
contains only the one JSON object.
