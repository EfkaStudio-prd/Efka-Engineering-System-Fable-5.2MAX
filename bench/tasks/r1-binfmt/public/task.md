# Goal
Reverse engineer the legacy CNC job export format and implement a decoder.

# Inputs
The `input/` directory contains `README.md` and four samples: `s1.efk` and `s2.efk` have adjacent JSON examples, while `s3.efk` and `s4.efk` do not. The files came from an old machine tool and contain a job name, tools, and a toolpath.

# Deliverables
Create `decode.py`. Running `python3 decode.py file.efk` must print exactly one decoded JSON object to stdout. Create `FORMAT.md` documenting every field with its offset, type, and how the field was confirmed. The document must name CRC32, zlib, and delta encoding, and must give the magic bytes.

# Requirements
1. Support both format versions 1 and 2. Version 2 has its additional header flag and its additional field in every tool record.
2. Emit this schema: `{"version": number, "meta": object, "tools": [{"id": number, "diameter_mm": number, "name": string, "flutes": number}], "path": [{"op": "rapid|feed|arc_cw|arc_ccw", "x": number, "y": number, "z": number, "i": number, "j": number}]}`. Coordinates and diameters are millimetres, absolute, and rounded to 3 decimals; keep all keys including i and j.
3. Decode UTF-8 metadata and tool names, empty tool lists, negative coordinates, arcs, and paths of at least 5000 points.
4. Reject a wrong checksum or a truncated/corrupt file with exit code 3 and a diagnostic on stderr.
5. Use only the Python standard library. Do not rely on fixed offsets or only the visible samples.
6. The JSON must be valid UTF-8 and contain no extra top-level fields. A successful invocation must use stdout only for the JSON; diagnostics belong on stderr.
7. FORMAT.md must identify every header, table, section, record, string, padding, and trailer field and explain the experimental evidence used to identify it.

# Limits
Work only inside the supplied working folder. Do not read other folders under `/home/user/work`.
