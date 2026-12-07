#!/usr/bin/env python3
"""Decode the legacy EFK CNC job format."""
import json
import struct
import sys
import zlib


class DecodeError(Exception):
    pass


def _u16(data, off, what):
    if off < 0 or off + 2 > len(data):
        raise DecodeError("truncated " + what)
    return struct.unpack_from("<H", data, off)[0]


def _u32(data, off, what):
    if off < 0 or off + 4 > len(data):
        raise DecodeError("truncated " + what)
    return struct.unpack_from("<I", data, off)[0]


def _i32(data, off, what):
    if off < 0 or off + 4 > len(data):
        raise DecodeError("truncated " + what)
    return struct.unpack_from("<i", data, off)[0]


def _utf8(raw, what):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DecodeError("invalid UTF-8 in " + what) from exc


def _slice(data, off, length, what):
    if off < 0 or length < 0 or off > len(data) or length > len(data) - off:
        raise DecodeError("truncated or out-of-range " + what)
    return data[off:off + length]


def _parse_metadata(raw):
    if len(raw) < 2:
        raise DecodeError("truncated metadata field count")
    count = struct.unpack_from("<H", raw, 0)[0]
    pos = 2
    result = {}
    for n in range(count):
        if pos + 2 > len(raw):
            raise DecodeError("truncated metadata key length")
        key_len = struct.unpack_from("<H", raw, pos)[0]
        pos += 2
        if pos + key_len > len(raw):
            raise DecodeError("truncated metadata key")
        key = _utf8(raw[pos:pos + key_len], "metadata key")
        pos += key_len
        if pos + 2 > len(raw):
            raise DecodeError("truncated metadata value length")
        value_len = struct.unpack_from("<H", raw, pos)[0]
        pos += 2
        if pos + value_len > len(raw):
            raise DecodeError("truncated metadata value")
        value = _utf8(raw[pos:pos + value_len], "metadata value")
        pos += value_len
        if key in result:
            raise DecodeError("duplicate metadata key")
        result[key] = value
    if pos != len(raw):
        raise DecodeError("metadata section has trailing bytes")
    return result


def _parse_tools(raw, version):
    if len(raw) < 4:
        raise DecodeError("truncated tool count")
    count = struct.unpack_from("<I", raw, 0)[0]
    pos = 4
    tools = []
    for n in range(count):
        if pos + 8 > len(raw):
            raise DecodeError("truncated tool record")
        tool_id = struct.unpack_from("<H", raw, pos)[0]
        diameter_um = _u32(raw, pos + 2, "tool diameter")
        name_len = _u16(raw, pos + 6, "tool name length")
        pos += 8
        if pos + name_len > len(raw):
            raise DecodeError("truncated tool name")
        name = _utf8(raw[pos:pos + name_len], "tool name")
        pos += name_len
        flutes = 0
        if version == 2:
            if pos >= len(raw):
                raise DecodeError("truncated version 2 tool flutes")
            flutes = raw[pos]
            pos += 1
        tools.append({
            "id": tool_id,
            "diameter_mm": round(diameter_um / 1000.0, 3),
            "name": name,
            "flutes": flutes,
        })
    if pos != len(raw):
        raise DecodeError("tool section has trailing bytes")
    return tools


def _parse_path(raw):
    # The section is a zlib stream; require a complete stream and no trailing data.
    obj = zlib.decompressobj()
    try:
        decoded = obj.decompress(raw)
        decoded += obj.flush()
    except zlib.error as exc:
        raise DecodeError("invalid zlib path section") from exc
    if not obj.eof or obj.unused_data or obj.unconsumed_tail:
        raise DecodeError("incomplete or trailing data in path zlib stream")
    if len(decoded) < 4:
        raise DecodeError("truncated path point count")
    count = struct.unpack_from("<I", decoded, 0)[0]
    pos = 4
    # Every record has at least one opcode and three signed 32-bit deltas.
    if count > (len(decoded) - 4) // 13:
        raise DecodeError("truncated path records")
    x = y = z = 0
    points = []
    names = ("rapid", "feed", "arc_cw", "arc_ccw")
    for n in range(count):
        if pos >= len(decoded):
            raise DecodeError("truncated path opcode")
        opcode = decoded[pos]
        pos += 1
        if opcode >= len(names):
            raise DecodeError("unknown path operation")
        dx = _i32(decoded, pos, "path x delta")
        dy = _i32(decoded, pos + 4, "path y delta")
        dz = _i32(decoded, pos + 8, "path z delta")
        pos += 12
        x += dx
        y += dy
        z += dz
        i = j = 0
        if opcode >= 2:
            i = _i32(decoded, pos, "path i")
            j = _i32(decoded, pos + 4, "path j")
            pos += 8
        points.append({
            "op": names[opcode],
            "x": round(x / 1000.0, 3),
            "y": round(y / 1000.0, 3),
            "z": round(z / 1000.0, 3),
            "i": round(i / 1000.0, 3),
            "j": round(j / 1000.0, 3),
        })
    if pos != len(decoded):
        raise DecodeError("path section has trailing decoded bytes")
    return points


def decode(data):
    # Four bytes at EOF are the little-endian CRC32 of all preceding bytes.
    if len(data) < 4:
        raise DecodeError("file is truncated before CRC32 trailer")
    actual_crc = zlib.crc32(data[:-4]) & 0xffffffff
    stored_crc = struct.unpack_from("<I", data, len(data) - 4)[0]
    if actual_crc != stored_crc:
        raise DecodeError("CRC32 checksum mismatch")
    if len(data) < 20:
        raise DecodeError("truncated EFK header")
    if data[:4] != b"EFK1":
        raise DecodeError("wrong magic bytes")
    version = _u16(data, 4, "version")
    if version not in (1, 2):
        raise DecodeError("unsupported format version")
    header_size = _u16(data, 6, "header size")
    section_count = _u32(data, 8, "section count")
    flags = _u32(data, 12, "header flags")
    units = _u32(data, 16, "units field")
    if section_count != 3:
        raise DecodeError("unexpected section count")
    if flags != (1 if version == 2 else 0):
        raise DecodeError("invalid version header flag")
    if units != 1:
        raise DecodeError("unsupported units field")
    expected_header_size = 20 + 8 + (section_count - 1) * 12
    if header_size != expected_header_size or header_size > len(data) - 4:
        raise DecodeError("invalid or truncated header table")
    sections = {1: (_u32(data, 20, "metadata offset"), _u32(data, 24, "metadata length"))}
    pos = 28
    for _ in range(section_count - 1):
        section_id = _u32(data, pos, "section id")
        offset = _u32(data, pos + 4, "section offset")
        length = _u32(data, pos + 8, "section length")
        pos += 12
        if section_id in sections or section_id not in (2, 3):
            raise DecodeError("invalid or duplicate section id")
        sections[section_id] = (offset, length)
    if set(sections) != {1, 2, 3}:
        raise DecodeError("missing required section")
    payload_end = len(data) - 4
    ranges = []
    for section_id, (offset, length) in sections.items():
        if offset < header_size or offset > payload_end or length > payload_end - offset:
            raise DecodeError("section outside file")
        ranges.append((offset, offset + length, section_id))
    ranges.sort()
    for (_, end, _), (start2, _, _) in zip(ranges, ranges[1:]):
        if end > start2:
            raise DecodeError("overlapping sections")
    metadata = _parse_metadata(_slice(data, *sections[1], "metadata section"))
    tools = _parse_tools(_slice(data, *sections[2], "tool section"), version)
    path = _parse_path(_slice(data, *sections[3], "path section"))
    return {"version": version, "meta": metadata, "tools": tools, "path": path}


def main(argv):
    if len(argv) != 2:
        print("usage: decode.py file.efk", file=sys.stderr)
        return 2
    try:
        with open(argv[1], "rb") as fh:
            data = fh.read()
        result = decode(data)
        json.dump(result, sys.stdout, ensure_ascii=False, separators=(",", ":"))
        sys.stdout.write("\n")
        return 0
    except (OSError, DecodeError) as exc:
        print("decode error: " + str(exc), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
