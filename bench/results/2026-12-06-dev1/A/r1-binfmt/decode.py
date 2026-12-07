#!/usr/bin/env python3
"""Decode the legacy EFK CNC job format."""
import json
import struct
import sys
import zlib
from pathlib import Path

MAGIC = b"EFK1"
HEADER_SIZE = 52


class DecodeError(Exception):
    pass


def fail(message):
    raise DecodeError(message)


def need(buf, pos, n, what):
    if n < 0 or pos < 0 or pos + n > len(buf):
        fail(f"truncated {what}")


def u16(buf, pos, what):
    need(buf, pos, 2, what)
    return struct.unpack_from("<H", buf, pos)[0]


def u32(buf, pos, what):
    need(buf, pos, 4, what)
    return struct.unpack_from("<I", buf, pos)[0]


def i32(buf, pos, what):
    need(buf, pos, 4, what)
    return struct.unpack_from("<i", buf, pos)[0]


def bounded_section(data, offset, length, name, limit):
    if offset < HEADER_SIZE or length < 0 or offset > limit or length > limit - offset:
        fail(f"invalid {name} section bounds")
    return data[offset:offset + length]


def read_string(buf, pos, what):
    length = u16(buf, pos, f"{what} length")
    pos += 2
    need(buf, pos, length, what)
    try:
        value = bytes(buf[pos:pos + length]).decode("utf-8", "strict")
    except UnicodeDecodeError as exc:
        fail(f"invalid UTF-8 in {what}: {exc}")
    return value, pos + length


def parse_metadata(section):
    pos = 0
    count = u16(section, pos, "metadata count")
    pos += 2
    meta = {}
    for index in range(count):
        key, pos = read_string(section, pos, f"metadata key {index}")
        value, pos = read_string(section, pos, f"metadata value {index}")
        # Duplicate keys make the mapping ambiguous and are not a valid object table.
        if key in meta:
            fail(f"duplicate metadata key {key!r}")
        meta[key] = value
    if pos != len(section):
        fail("unexpected bytes after metadata section")
    return meta


def parse_tools(section, version):
    pos = 0
    count = u32(section, pos, "tool count")
    pos += 4
    tools = []
    for index in range(count):
        tool_id = u16(section, pos, f"tool {index} id")
        pos += 2
        diameter = u32(section, pos, f"tool {index} diameter")
        pos += 4
        name, pos = read_string(section, pos, f"tool {index} name")
        flutes = 0
        if version == 2:
            need(section, pos, 1, f"tool {index} flutes")
            flutes = section[pos]
            pos += 1
        tools.append({
            "id": tool_id,
            "diameter_mm": round(diameter / 1000.0, 3),
            "name": name,
            "flutes": flutes,
        })
    if pos != len(section):
        fail("unexpected bytes after tool section")
    return tools


def parse_path(section):
    # The section itself is one complete zlib stream; the CRC trailer is outside it.
    try:
        dec = zlib.decompressobj()
        raw = dec.decompress(section)
        raw += dec.flush()
    except zlib.error as exc:
        fail(f"invalid zlib path stream: {exc}")
    if not dec.eof or dec.unused_data or dec.unconsumed_tail:
        fail("truncated or trailing data in zlib path stream")

    pos = 0
    count = u32(raw, pos, "path point count")
    pos += 4
    x = y = z = i = j = 0
    path = []
    op_names = {0: "rapid", 1: "feed", 2: "arc_cw", 3: "arc_ccw"}
    for index in range(count):
        need(raw, pos, 1, f"path point {index} operation")
        operation = raw[pos]
        pos += 1
        if operation not in op_names:
            fail(f"unknown path operation {operation} at point {index}")
        x += i32(raw, pos, f"path point {index} x delta")
        pos += 4
        y += i32(raw, pos, f"path point {index} y delta")
        pos += 4
        z += i32(raw, pos, f"path point {index} z delta")
        pos += 4
        if operation in (2, 3):
            i += i32(raw, pos, f"path point {index} i delta")
            pos += 4
            j += i32(raw, pos, f"path point {index} j delta")
            pos += 4
        path.append({
            "op": op_names[operation],
            "x": round(x / 1000.0, 3),
            "y": round(y / 1000.0, 3),
            "z": round(z / 1000.0, 3),
            "i": round(i / 1000.0, 3),
            "j": round(j / 1000.0, 3),
        })
    if pos != len(raw):
        fail("unexpected bytes after path records")
    return path


def decode(data):
    if len(data) < HEADER_SIZE + 4:
        fail("file is truncated")
    if data[:4] != MAGIC:
        fail("bad magic bytes")

    # Fixed preamble plus the three descriptors used by this format.  The
    # descriptor words are read by their declared header positions, not by
    # sample-specific offsets.
    version, header_size = struct.unpack_from("<HH", data, 4)
    section_count, flags, reserved = struct.unpack_from("<III", data, 8)
    if version not in (1, 2):
        fail(f"unsupported format version {version}")
    if header_size < HEADER_SIZE or header_size > len(data) - 4:
        fail("invalid header size")
    if section_count != 3:
        fail(f"expected 3 sections, got {section_count}")
    if bool(flags & 1) != (version == 2):
        fail("version/header flag mismatch")
    # reserved is currently a format marker.  It is retained in parsing so
    # the complete header is checked, but is intentionally not exposed.
    _ = reserved

    # metadata and tools carry a kind word (2 and 3); the path is the third,
    # implicit section and therefore has only offset and length in the header.
    meta_offset, meta_length, meta_kind = struct.unpack_from("<III", data, 20)
    tool_offset, tool_length, tool_kind = struct.unpack_from("<III", data, 32)
    path_offset, path_length = struct.unpack_from("<II", data, 44)
    if meta_kind != 2 or tool_kind != 3:
        fail("invalid section kind")
    limit = len(data) - 4
    meta = bounded_section(data, meta_offset, meta_length, "metadata", limit)
    tools_sec = bounded_section(data, tool_offset, tool_length, "tool", limit)
    path_sec = bounded_section(data, path_offset, path_length, "path", limit)

    sections = [(meta_offset, meta_length, "metadata"),
                (tool_offset, tool_length, "tool"),
                (path_offset, path_length, "path")]
    if meta_offset < header_size:
        fail("metadata overlaps header")
    # Sections are ordered and gaps are alignment padding.  Every observed
    # gap is zero-filled and therefore cannot hide another section.
    previous_end = header_size
    for offset, length, name in sections:
        if offset < previous_end:
            fail(f"overlapping {name} section")
        gap = data[previous_end:offset]
        if any(gap):
            fail(f"non-zero padding before {name} section")
        if offset % 4 or length < 0:
            fail(f"invalid alignment for {name} section")
        previous_end = offset + length
    if path_offset + path_length != limit:
        fail("path section does not end before CRC trailer")

    expected_crc = struct.unpack_from("<I", data, limit)[0]
    actual_crc = zlib.crc32(data[:limit]) & 0xffffffff
    if expected_crc != actual_crc:
        fail("CRC32 checksum mismatch")

    return {
        "version": version,
        "meta": parse_metadata(meta),
        "tools": parse_tools(tools_sec, version),
        "path": parse_path(path_sec),
    }


def main(argv):
    if len(argv) != 2:
        print("usage: decode.py FILE", file=sys.stderr)
        return 3
    try:
        data = Path(argv[1]).read_bytes()
        result = decode(data)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (OSError, DecodeError, struct.error) as exc:
        print(f"decode error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
