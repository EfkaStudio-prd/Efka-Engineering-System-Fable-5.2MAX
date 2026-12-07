#!/usr/bin/env python3
"""Decode the legacy EFK CNC job format."""
import json
import struct
import sys
import zlib


class DecodeError(Exception):
    pass


def need(condition, message):
    if not condition:
        raise DecodeError(message)


def u16(data, pos, end, label):
    need(pos + 2 <= end, f"truncated {label}")
    return struct.unpack_from("<H", data, pos)[0], pos + 2


def u32(data, pos, end, label):
    need(pos + 4 <= end, f"truncated {label}")
    return struct.unpack_from("<I", data, pos)[0], pos + 4


def i32(data, pos, end, label):
    need(pos + 4 <= end, f"truncated {label}")
    return struct.unpack_from("<i", data, pos)[0], pos + 4


def mm(value):
    """Convert the integer micrometre unit to a JSON-friendly 3-place number."""
    value = round(value / 1000.0, 3)
    if value == 0:
        return 0
    if value.is_integer():
        return int(value)
    return value


def decode(data):
    # The trailer is a little-endian CRC32 over every preceding byte.
    need(len(data) >= 4, "truncated file (missing CRC32 trailer)")
    expected = struct.unpack_from("<I", data, len(data) - 4)[0]
    actual = zlib.crc32(data[:-4]) & 0xffffffff
    need(actual == expected, "CRC32 checksum mismatch")

    need(len(data) >= 16, "truncated header")
    need(data[:4] == b"EFK1", "bad magic (expected EFK1)")
    version, header_size = struct.unpack_from("<HH", data, 4)
    need(version in (1, 2), f"unsupported format version {version}")
    section_count = struct.unpack_from("<I", data, 8)[0]
    flags = struct.unpack_from("<I", data, 12)[0]
    need(section_count > 0, "header has no sections")
    table_end = 16 + section_count * 12
    need(header_size >= table_end, "invalid header size")
    need(header_size <= len(data) - 4, "truncated header")
    if version == 2:
        need(flags & 1, "version 2 header flag is missing")
    else:
        need((flags & 1) == 0, "version 1 has version 2 header flag")

    sections = {}
    for index in range(section_count):
        at = 16 + index * 12
        kind, off, size = struct.unpack_from("<III", data, at)
        need(kind in (1, 2, 3), f"unknown section type {kind}")
        need(kind not in sections, f"duplicate section type {kind}")
        need(off >= header_size, f"section {kind} overlaps header")
        need(off <= len(data) - 4 and size <= len(data) - 4 - off,
             f"section {kind} is outside file")
        sections[kind] = (off, size)
    need(set(sections) == {1, 2, 3}, "missing required section")
    spans = sorted((off, off + size, kind) for kind, (off, size) in sections.items())
    for (_, previous_end, previous_kind), (start, _, kind) in zip(spans, spans[1:]):
        need(start >= previous_end,
             f"sections {previous_kind} and {kind} overlap")

    # Metadata is a u16 count followed by length-prefixed UTF-8 key/value pairs.
    off, size = sections[1]
    end = off + size
    pos = off
    count, pos = u16(data, pos, end, "metadata count")
    meta = {}
    for _ in range(count):
        key_len, pos = u16(data, pos, end, "metadata key length")
        need(pos + key_len <= end, "truncated metadata key")
        key_bytes = data[pos:pos + key_len]
        pos += key_len
        value_len, pos = u16(data, pos, end, "metadata value length")
        need(pos + value_len <= end, "truncated metadata value")
        value_bytes = data[pos:pos + value_len]
        pos += value_len
        try:
            key = key_bytes.decode("utf-8")
            value = value_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DecodeError(f"invalid UTF-8 in metadata: {exc}") from None
        meta[key] = value
    need(pos == end, "unexpected metadata bytes or padding")

    # Tools: count u32; each record has id u16, diameter u32 micrometres,
    # name (u16 byte length + UTF-8), and, in v2, flutes u8.
    off, size = sections[2]
    end = off + size
    pos = off
    tool_count, pos = u32(data, pos, end, "tool count")
    tools = []
    for index in range(tool_count):
        tool_id, pos = u16(data, pos, end, f"tool {index} id")
        diameter, pos = u32(data, pos, end, f"tool {index} diameter")
        name_len, pos = u16(data, pos, end, f"tool {index} name length")
        need(pos + name_len <= end, f"truncated tool {index} name")
        name_bytes = data[pos:pos + name_len]
        pos += name_len
        flutes = 0
        if version == 2:
            need(pos < end, f"truncated tool {index} flutes")
            flutes = data[pos]
            pos += 1
        try:
            name = name_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DecodeError(f"invalid UTF-8 in tool {index} name: {exc}") from None
        tools.append({"id": tool_id, "diameter_mm": mm(diameter),
                      "name": name, "flutes": flutes})
    need(pos == end, "unexpected tool bytes or padding")

    # Path section is a zlib stream. Its uncompressed body starts with a u32
    # point count, then each point is op u8 plus delta x/y/z i32 values;
    # arc points append absolute i/j i32 values. Units are micrometres.
    off, size = sections[3]
    try:
        stream = zlib.decompressobj()
        raw = stream.decompress(data[off:off + size])
        raw += stream.flush()
        need(stream.eof, "truncated zlib path stream")
        need(not stream.unused_data and not stream.unconsumed_tail,
             "unexpected bytes after zlib path stream")
    except zlib.error as exc:
        raise DecodeError(f"invalid zlib path stream: {exc}") from None
    end = len(raw)
    pos = 0
    point_count, pos = u32(raw, pos, end, "path point count")
    path = []
    x = y = z = 0
    op_names = {0: "rapid", 1: "feed", 2: "arc_cw", 3: "arc_ccw"}
    for index in range(point_count):
        need(pos < end, f"truncated path record {index}")
        op_code = raw[pos]
        pos += 1
        need(op_code in op_names, f"unknown path operation {op_code}")
        dx, pos = i32(raw, pos, end, f"path {index} x delta")
        dy, pos = i32(raw, pos, end, f"path {index} y delta")
        dz, pos = i32(raw, pos, end, f"path {index} z delta")
        x += dx
        y += dy
        z += dz
        i = j = 0
        if op_code in (2, 3):
            i, pos = i32(raw, pos, end, f"path {index} i")
            j, pos = i32(raw, pos, end, f"path {index} j")
        path.append({"op": op_names[op_code], "x": mm(x), "y": mm(y),
                     "z": mm(z), "i": mm(i), "j": mm(j)})
    need(pos == end, "unexpected bytes after path records")

    return {"version": version, "meta": meta, "tools": tools, "path": path}


def main(argv):
    if len(argv) != 2:
        print(f"usage: {argv[0]} file.efk", file=sys.stderr)
        return 3
    try:
        with open(argv[1], "rb") as stream:
            data = stream.read()
        result = decode(data)
        json.dump(result, sys.stdout, ensure_ascii=False, separators=(",", ":"))
        sys.stdout.write("\n")
        return 0
    except (OSError, DecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
