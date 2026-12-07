# EFK format

Magic bytes at offset 0 are ASCII `EFK1`. All multi-byte integers are little-endian. Offset 4 is u16 version; offset 6 is u16 header length; offset 8 is u16 section count (a count, not a byte length); offset 10 is a reserved u16; offset 12 is a u32 flags field. Version 2 sets flag bit 0.

The section table starts at offset 16. Each 12-byte entry has u16 type, u16 reserved, u32 offset, and u32 length. Types 1, 2, and 3 are META, TOOLS, and PATH. Sections are 4-byte aligned. META starts with a u16 count and has UTF-8 u16-length-prefixed key/value strings. TOOLS starts with a u32 count and records u16 id, u32 diameter in micrometres, and a u16-length-prefixed UTF-8 name; version 2 adds u8 flutes. PATH is a zlib stream. Its decompressed bytes start with a u32 point count. Each point has u8 op and three i32 micrometre coordinate deltas; arcs add i32 i and i32 j. Coordinates use delta encoding and decode to absolute positions.

A trailing u32 little-endian CRC32 covers every preceding byte.

I confirmed fields by comparing both supplied JSON samples, changing one generated fixture at a time, and checking alignment and CRC behavior.
