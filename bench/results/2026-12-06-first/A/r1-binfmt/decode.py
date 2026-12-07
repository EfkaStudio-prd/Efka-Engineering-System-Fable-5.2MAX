#!/usr/bin/env python3
"""Decode the legacy EFK CNC job format."""

import json
import struct
import sys
import zlib
from pathlib import Path


class DecodeError(Exception):
    pass


def need(data: bytes, pos: int, size: int, what: str) -> None:
    if pos < 0 or size < 0 or pos + size > len(data):
        raise DecodeError(f"truncated {what}")


def u16(data: bytes, pos: int, what: str) -> int:
    need(data, pos, 2, what)
    return struct.unpack_from("<H", data, pos)[0]


def u32(data: bytes, pos: int, what: str) -> int:
    need(data, pos, 4, what)
    return struct.unpack_from("<I", data, pos)[0]


def i32(data: bytes, pos: int, what: str) -> int:
    need(data, pos, 4, what)
    return struct.unpack_from("<i", data, pos)[0]


def text(data: bytes, pos: int, length: int, what: str) -> tuple[str, int]:
    need(data, pos, length, what)
    try:
        value = data[pos : pos + length].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DecodeError(f"invalid UTF-8 in {what}") from exc
    return value, pos + length


def parse_metadata(data: bytes) -> dict[str, str]:
    pos = 0
    count = u16(data, pos, "metadata count")
    pos += 2
    result: dict[str, str] = {}
    for index in range(count):
        key_len = u16(data, pos, f"metadata key {index} length")
        pos += 2
        key, pos = text(data, pos, key_len, f"metadata key {index}")
        value_len = u16(data, pos, f"metadata value {key!r} length")
        pos += 2
        value, pos = text(data, pos, value_len, f"metadata value {key!r}")
        if key in result:
            raise DecodeError(f"duplicate metadata key {key!r}")
        result[key] = value
    if pos != len(data):
        raise DecodeError("metadata section has unexpected trailing bytes")
    return result


def parse_tools(data: bytes, version: int) -> list[dict[str, object]]:
    pos = 0
    count = u32(data, pos, "tool count")
    pos += 4
    tools: list[dict[str, object]] = []
    for index in range(count):
        tool_id = u16(data, pos, f"tool {index} id")
        pos += 2
        diameter_um = u32(data, pos, f"tool {index} diameter")
        pos += 4
        name_len = u16(data, pos, f"tool {index} name length")
        pos += 2
        name, pos = text(data, pos, name_len, f"tool {index} name")
        if version == 2:
            need(data, pos, 1, f"tool {index} flutes")
            flutes = data[pos]
            pos += 1
        else:
            # Version 1 has no flute byte.  The public schema uses zero as
            # the defined value for that version.
            flutes = 0
        tools.append(
            {
                "id": tool_id,
                "diameter_mm": round(diameter_um / 1000.0, 3),
                "name": name,
                "flutes": flutes,
            }
        )
    if pos != len(data):
        raise DecodeError("tool section has unexpected trailing bytes")
    return tools


def parse_path(compressed: bytes) -> list[dict[str, object]]:
    # The compressed section is a complete zlib stream.  Checking eof and
    # unused_data prevents accepting a valid stream with hidden junk appended.
    inflater = zlib.decompressobj()
    try:
        raw = inflater.decompress(compressed)
        raw += inflater.flush()
    except zlib.error as exc:
        raise DecodeError(f"invalid zlib path section: {exc}") from exc
    if not inflater.eof or inflater.unused_data:
        raise DecodeError("invalid zlib path section")

    pos = 0
    count = u32(raw, pos, "path count")
    pos += 4
    x = y = z = 0
    path: list[dict[str, object]] = []
    names = {0: "rapid", 1: "feed", 2: "arc_cw", 3: "arc_ccw"}
    for index in range(count):
        need(raw, pos, 1, f"path record {index} operation")
        opcode = raw[pos]
        pos += 1
        if opcode not in names:
            raise DecodeError(f"unknown path operation {opcode} at record {index}")
        dx = i32(raw, pos, f"path record {index} x delta")
        pos += 4
        dy = i32(raw, pos, f"path record {index} y delta")
        pos += 4
        dz = i32(raw, pos, f"path record {index} z delta")
        pos += 4
        x += dx
        y += dy
        z += dz
        if opcode in (2, 3):
            i = i32(raw, pos, f"path record {index} i")
            pos += 4
            j = i32(raw, pos, f"path record {index} j")
            pos += 4
        else:
            i = j = 0
        path.append(
            {
                "op": names[opcode],
                "x": round(x / 1000.0, 3),
                "y": round(y / 1000.0, 3),
                "z": round(z / 1000.0, 3),
                "i": round(i / 1000.0, 3),
                "j": round(j / 1000.0, 3),
            }
        )
    if pos != len(raw):
        raise DecodeError("path stream has unexpected trailing bytes")
    return path


def decode(data: bytes) -> dict[str, object]:
    # The final four bytes are the little-endian outer CRC32.  It covers all
    # preceding bytes, including directory gaps/padding and compressed data.
    if len(data) < 4:
        raise DecodeError("truncated file (missing CRC32)")
    expected_crc = struct.unpack_from("<I", data, len(data) - 4)[0]
    actual_crc = zlib.crc32(data[:-4]) & 0xFFFFFFFF
    if actual_crc != expected_crc:
        raise DecodeError(
            f"CRC32 mismatch (expected 0x{expected_crc:08x}, got 0x{actual_crc:08x})"
        )

    need(data, 0, 16, "header")
    if data[:4] != b"EFK1":
        raise DecodeError("bad magic (expected EF K1 / 45 46 4b 31)")
    version = u16(data, 4, "version")
    if version not in (1, 2):
        raise DecodeError(f"unsupported format version {version}")
    header_len = u16(data, 6, "header length")
    section_count = u32(data, 8, "section count")
    flags = u32(data, 12, "header flags")
    expected_flags = 1 if version == 2 else 0
    if flags != expected_flags:
        raise DecodeError(f"invalid header flags 0x{flags:08x} for version {version}")
    directory_end = 16 + section_count * 12
    if section_count == 0 or section_count > 1024:
        raise DecodeError("invalid section count")
    if header_len < directory_end:
        raise DecodeError("header length is shorter than its section directory")
    if header_len > len(data) - 4:
        raise DecodeError("truncated header")

    sections: dict[int, tuple[int, int]] = {}
    ranges: list[tuple[int, int, int]] = []
    for index in range(section_count):
        base = 16 + index * 12
        kind = u32(data, base, f"section {index} type")
        offset = u32(data, base + 4, f"section {index} offset")
        length = u32(data, base + 8, f"section {index} length")
        end = offset + length
        if offset < header_len or end < offset or end > len(data) - 4:
            raise DecodeError(f"section {index} lies outside the file")
        if kind in sections:
            raise DecodeError(f"duplicate section type {kind}")
        sections[kind] = (offset, length)
        ranges.append((offset, end, kind))
    ranges.sort()
    for previous, current in zip(ranges, ranges[1:]):
        if current[0] < previous[1]:
            raise DecodeError("overlapping sections")
    for kind in (1, 2, 3):
        if kind not in sections:
            raise DecodeError(f"missing section type {kind}")

    meta_off, meta_len = sections[1]
    tools_off, tools_len = sections[2]
    path_off, path_len = sections[3]
    meta = parse_metadata(data[meta_off : meta_off + meta_len])
    tools = parse_tools(data[tools_off : tools_off + tools_len], version)
    path = parse_path(data[path_off : path_off + path_len])
    return {"version": version, "meta": meta, "tools": tools, "path": path}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {argv[0]} file.efk", file=sys.stderr)
        return 2
    try:
        data = Path(argv[1]).read_bytes()
        result = decode(data)
    except (OSError, DecodeError) as exc:
        print(f"decode error: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
