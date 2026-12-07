"""Generate an EFK fixture for hidden test maintenance."""
import struct
import sys
import zlib

def make(version, meta, tools, points):
    m = struct.pack('<H', len(meta))
    for key, value in meta.items():
        kb = key.encode('utf-8')
        vb = value.encode('utf-8')
        m += struct.pack('<H', len(kb)) + kb + struct.pack('<H', len(vb)) + vb
    t = struct.pack('<I', len(tools))
    for ident, diameter, name, flutes in tools:
        nb = name.encode('utf-8')
        t += struct.pack('<HIH', ident, diameter, len(nb)) + nb
        if version == 2:
            t += struct.pack('<B', flutes)
    raw = struct.pack('<I', len(points))
    last = [0, 0, 0]
    opcodes = {'rapid': 0, 'feed': 1, 'arc_cw': 2, 'arc_ccw': 3}
    for point in points:
        op = opcodes[point[0]]
        now = [round(point[1] * 1000), round(point[2] * 1000), round(point[3] * 1000)]
        raw += struct.pack('<Biii', op, *(now[i] - last[i] for i in range(3)))
        last = now
        if op >= 2:
            raw += struct.pack('<ii', round(point[4] * 1000), round(point[5] * 1000))
    sections = [(1, m), (2, t), (3, zlib.compress(raw, 9))]
    header_len = 16 + len(sections) * 12
    out = bytearray(struct.pack('<4sHHHHI', b'EFK1', version, header_len, len(sections), 0, 1 if version == 2 else 0))
    table_at = len(out)
    out.extend(b'\0' * (len(sections) * 12))
    entries = []
    for typ, section in sections:
        while len(out) % 4:
            out.append(0)
        offset = len(out)
        out.extend(section)
        entries.append((typ, offset, len(section)))
    for i, (typ, offset, length) in enumerate(entries):
        struct.pack_into('<HHII', out, table_at + i * 12, typ, 0, offset, length)
    out.extend(struct.pack('<I', zlib.crc32(out) & 0xffffffff))
    return bytes(out)

if __name__ == '__main__':
    target = sys.argv[1]
    fixture = make(2, {'job_name': 'generated'}, [(4, 2500, 'tool', 3)],
                   [('rapid', 0, 0, 2, 0, 0), ('feed', 1, 2, 1, 0, 0)])
    with open(target, 'wb') as stream:
        stream.write(fixture)
