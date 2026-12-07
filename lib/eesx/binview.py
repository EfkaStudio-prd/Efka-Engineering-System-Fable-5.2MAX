"""Read-only static triage for unknown binary files."""
import datetime
import hashlib
import math
import re
import struct
import zipfile


def _offset(value):
    value = str(value).strip()
    return int(value, 16) if value.lower().startswith("0x") else int(value, 10)

def _u(data, off, fmt, endian="<"):
    size = struct.calcsize(endian + fmt)
    if off < 0 or off + size > len(data):
        raise ValueError("truncated data at 0x%x" % max(off, 0))
    return struct.unpack_from(endian + fmt, data, off)[0]

def _kind(data):
    if data.startswith(b"MZ") and len(data) >= 64:
        pe_offset = struct.unpack_from("<I", data, 60)[0]
        if pe_offset + 4 <= len(data) and data[pe_offset:pe_offset + 4] == b"PE\0\0":
            return "pe"
    if data.startswith(b"\xca\xfe\xba\xbe") and len(data) >= 8:
        java_major = struct.unpack_from(">H", data, 6)[0]
        fat_arches = struct.unpack_from(">I", data, 4)[0]
        if not (0 <= java_major <= 100) or java_major < 45:
            if 0 < fat_arches <= 64: return "macho"
        else:
            return "java"
    tests = ((b"\x7fELF", "elf"), (b"PK", "zip"), (b"\x1f\x8b", "gzip"),
             (b"BZh", "bzip2"), (b"\xfd7zXZ\x00", "xz"), (b"(\xb5/\xfd", "zstd"), (b"7z\xbc\xaf\x27\x1c", "7z"),
             (b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpeg"), (b"GIF87a", "gif"), (b"GIF89a", "gif"),
             (b"%PDF", "pdf"), (b"SQLite format 3\x00", "sqlite"), (b"\xca\xfe\xba\xbe", "java"),
             (b"dex\n", "dex"), (b"\x00asm", "wasm"), (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "ole2"),
             (b"RIFF", "riff"))
    for magic, name in tests:
        if data.startswith(magic): return name
    if len(data) >= 4 and data[:4] in (b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe"): return "macho"
    if len(data) >= 265 and data[257:262] == b"ustar": return "tar"
    if data.startswith(b"\xca\xfe\xba\xbe") or data.startswith(b"\xbe\xba\xfe\xca"): return "java"
    try:
        text = data.decode("utf-8")
        if text and sum(c.isprintable() or c in "\r\n\t" for c in text) / len(text) > .9: return "text"
    except UnicodeDecodeError: pass
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try: data.decode("utf-16")
        except UnicodeDecodeError: pass
        else: return "text"
    return "data"

def _entropy(data):
    if not data: return 0.0
    counts = [0] * 256
    for byte in data: counts[byte] += 1
    n = len(data)
    return -sum((c / n) * math.log(c / n, 2) for c in counts if c)

def _ranges(blocks):
    merged=[]
    for start, end in blocks:
        if merged and start <= merged[-1][1]: merged[-1] = (merged[-1][0], end)
        else: merged.append((start, end))
    return merged[:8]

def _cstr(data, off, limit=4096):
    if off < 0 or off >= len(data): return ""
    end = data.find(b"\0", off, min(len(data), off + limit))
    return data[off:end if end >= 0 else min(len(data), off + limit)].decode("utf-8", "replace")

def _elf(data, facts, lines):
    if len(data) < 16: lines.append("ERROR: truncated ELF header"); return
    cls, enc = data[4], data[5]; endian = "<" if enc == 1 else ">" if enc == 2 else None
    if cls not in (1, 2) or endian is None: lines.append("ERROR: unsupported ELF class or byte order"); return
    is64 = cls == 2; p = "Q" if is64 else "I"; eh = 64 if is64 else 52
    if len(data) < eh: lines.append("ERROR: truncated ELF header"); return
    etype = _u(data, 16, "H", endian); machine = _u(data, 18, "H", endian)
    entry = _u(data, 24, p, endian); phoff = _u(data, 32 if is64 else 28, p, endian)
    shoff = _u(data, 40 if is64 else 32, p, endian); phents = _u(data, 54 if is64 else 42, "H", endian)
    phnum = _u(data, 56 if is64 else 44, "H", endian); shents = _u(data, 58 if is64 else 46, "H", endian)
    shnum = _u(data, 60 if is64 else 48, "H", endian); shstr = _u(data, 62 if is64 else 50, "H", endian)
    names = {1:"REL", 2:"EXEC", 3:"DYN", 4:"CORE"}; machines = {3:"x86", 62:"x86-64", 40:"ARM", 183:"AArch64", 243:"RISC-V", 8:"MIPS", 20:"PowerPC"}
    facts.update(elf_class=64 if is64 else 32, elf_type=names.get(etype, str(etype)),
                 machine=machines.get(machine, str(machine)), entry_point="0x%x" % entry)
    lines.append("ELF: %d-bit %s %s entry 0x%x" % (64 if is64 else 32, facts["elf_type"], facts["machine"], entry))
    if phoff + phents * phnum > len(data) or shoff + shents * shnum > len(data): lines.append("ERROR: truncated ELF tables"); return
    phdrs=[]
    for i in range(phnum):
        off = phoff + i * phents; ptype = _u(data, off, "I", endian)
        poff = _u(data, off + (8 if is64 else 4), p, endian)
        psz = _u(data, off + (32 if is64 else 16), p, endian)
        phdrs.append((ptype, poff, psz))
        if ptype == 3:
            if poff + psz > len(data): lines.append("ERROR: truncated ELF interpreter"); break
            facts["interpreter"] = data[poff:poff+psz].split(b"\0", 1)[0].decode("utf8", "replace")
    sections=[]; shraw=[]
    for i in range(shnum):
        off = shoff + i * shents; no = _u(data, off, "I", endian)
        st = _u(data, off + 4, "I", endian)
        so = _u(data, off + (24 if is64 else 16), p, endian)
        sz = _u(data, off + (32 if is64 else 20), p, endian)
        if st != 8 and so + sz > len(data):
            lines.append("ERROR: truncated ELF section data")
        shraw.append((no, st, so, sz));
    shstr_data=b""
    if shstr < len(shraw):
        _,_,so,sz=shraw[shstr]
        if so + sz <= len(data): shstr_data=data[so:so+sz]
    for no, st, so, sz in shraw:
        name=_cstr(shstr_data, no); sections.append((name, st, so, sz))
    facts["sections"] = sections[:40]; facts["stripped"] = not any(x[0] == ".symtab" for x in sections)
    lines.append("Sections: " + (", ".join(x[0] or "<unnamed>" for x in sections[:40]) or "none"))
    lines.append("Symbols: " + ("stripped" if facts["stripped"] else ".symtab present"))
    dyn = next((x for x in sections if x[0] == ".dynamic"), None); dynstr = next((x for x in sections if x[0] == ".dynstr"), None)
    needed=[]
    if dyn and dynstr and dyn[2] + dyn[3] <= len(data) and dynstr[2] + dynstr[3] <= len(data):
        step=16 if is64 else 8
        for off in range(dyn[2], dyn[2] + dyn[3], step):
            tag=_u(data, off, p, endian); valx=_u(data, off+8 if is64 else off+4, p, endian)
            if tag == 1: needed.append(_cstr(data, dynstr[2] + valx))
            if tag == 0: break
    facts["needed_libraries"] = needed; lines.append("Needed libraries: " + (", ".join(needed) or "none"))
    dynsym = next((x for x in sections if x[0] == ".dynsym"), None); imports=[]
    if dynsym and dynstr and dynsym[2] + dynsym[3] <= len(data):
        entsize=24 if is64 else 16; count=dynsym[3] // entsize
        for i in range(min(count, 1000)):
            off=dynsym[2]+i*entsize; nameoff=_u(data, off, "I", endian); shnd=_u(data, off+6 if is64 else off+14, "H", endian)
            if shnd == 0 and nameoff: imports.append(_cstr(data, dynstr[2]+nameoff))
    facts["imported_symbols"] = imports[:60]; lines.append("Imported symbols: " + (", ".join(imports[:60]) or "none"))

def _pe(data, facts, lines):
    if len(data) < 64: lines.append("ERROR: truncated PE header"); return
    peoff=_u(data, 60, "I");
    if peoff + 24 > len(data) or data[peoff:peoff+4] != b"PE\0\0": lines.append("ERROR: missing PE signature"); return
    machine, count, stamp, _, _, optsize, chars=struct.unpack_from("<HHIIIHH", data, peoff+4); opt=peoff+24
    if opt+optsize > len(data): lines.append("ERROR: truncated PE optional header"); return
    magic = _u(data, opt, "H"); is64 = magic == 0x20b
    entry = _u(data, opt + 16, "I")
    imagebase = _u(data, opt + 24, "Q" if is64 else "I")
    subsystem = _u(data, opt + 68, "H")
    timestamp_utc = datetime.datetime.utcfromtimestamp(stamp).isoformat() + "Z"
    facts.update(machine={0x14c: "x86", 0x8664: "x86-64", 0x1c0: "ARM", 0xaa64: "AArch64"}.get(machine, str(machine)),
                 section_count=count, timestamp=stamp, timestamp_utc=timestamp_utc,
                 subsystem=subsystem, dll=bool(chars & 0x2000), entry_point="0x%x" % (imagebase + entry))
    lines.append("PE: %s sections=%d timestamp=%d (%s)" % (facts["machine"],count,stamp,facts["timestamp_utc"]))
    data_dirs=opt+(112 if is64 else 96); dirs=[]
    if data_dirs+8*16 <= opt+optsize: dirs=[(_u(data,data_dirs+i*8,"I"),_u(data,data_dirs+i*8+4,"I")) for i in range(16)]
    secbase=opt+optsize; sections=[]
    for i in range(count):
        off=secbase+i*40
        if off+40>len(data): lines.append("ERROR: truncated PE sections"); break
        name=data[off:off+8].split(b"\0",1)[0].decode("ascii","replace"); vs,va,rawsz,rawoff=struct.unpack_from("<IIII",data,off+8)
        if rawoff + rawsz > len(data):
            lines.append("ERROR: truncated PE section %s" % name)
        chunk = data[rawoff:rawoff + rawsz] if rawoff + rawsz <= len(data) else b""
        sections.append((name, va, vs, rawsz, rawoff, _entropy(chunk)))
    facts["sections"] = sections
    facts["clr"] = bool(len(dirs) > 14 and dirs[14][0] and dirs[14][1])
    imports = {}
    def rva_file_offset(rva):
        for _, va, size, raw_size, raw_off, _ in sections:
            span = max(size, raw_size)
            if va <= rva < va + span:
                return raw_off + (rva - va)
        return None
    if len(dirs) > 1 and dirs[1][0]:
        imp_off = rva_file_offset(dirs[1][0])
        if imp_off is not None:
            for index in range(256):
                row = imp_off + index * 20
                if row + 20 > len(data):
                    lines.append("ERROR: truncated PE import directory"); break
                oft, _, _, name_rva, thunk = struct.unpack_from("<IIIII", data, row)
                if not (oft or name_rva or thunk): break
                name_off = rva_file_offset(name_rva)
                dll = _cstr(data, name_off) if name_off is not None else "<invalid>"
                names = []; thunk_rva = oft or thunk; thunk_off = rva_file_offset(thunk_rva)
                if thunk_off is not None:
                    width = 8 if is64 else 4; ordinal_bit = 1 << (width * 8 - 1)
                    for item in range(256):
                        toff = thunk_off + item * width
                        if toff + width > len(data): break
                        value = _u(data, toff, "Q" if is64 else "I")
                        if value == 0: break
                        if value & ordinal_bit: names.append("ordinal_%d" % (value & 0xffff)); continue
                        noff = rva_file_offset(value)
                        names.append(_cstr(data, noff + 2) if noff is not None else "<invalid>")
                        if len(names) >= 8: break
                imports[dll] = names[:8]
    facts["imports"] = imports
    lines.append("Sections: " + (", ".join(x[0] for x in sections) or "none"))
    lines.append("Imports: " + (", ".join(imports) or "none"))
    lines.append("CLR/.NET: " + ("yes" if facts["clr"] else "no"))

def _zip(data, facts, lines):
    members=[]
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(data)) as archive:
            for item in archive.infolist()[:40]: members.append((item.filename,item.file_size,item.compress_size))
    except (zipfile.BadZipFile, OSError) as error: lines.append("ERROR: invalid ZIP: " + str(error))
    facts["members"] = members
    names=[x[0].lower() for x in members]; guess="plain zip"
    signatures = (("[Content_Types].xml", "docx/xlsx/pptx"), ("word/", "docx"),
                  ("xl/", "xlsx"), ("ppt/", "pptx"),
                  ("meta-inf/manifest.mf", "jar"), ("androidmanifest.xml", "apk"))
    for suffix, label in signatures:
        if any(x == suffix or x.startswith(suffix) for x in names): guess=label; break
    facts["zip_guess"] = guess; lines.append("ZIP: %d members, guess %s" % (len(members),guess))

def _strings(data, minimum, maximum, facts, lines):
    ascii_items=[(m.start(),m.group().decode("ascii","replace")) for m in re.finditer(rb"[ -~]{%d,}" % minimum,data)]
    utf_items=[]
    for m in re.finditer(rb"(?:[ -~]\x00){%d,}" % minimum,data): utf_items.append((m.start(),m.group().decode("utf-16le","replace").rstrip("\x00")))
    items = sorted(set(ascii_items + utf_items), key=lambda x: x[0])
    facts["ascii_strings"] = len(ascii_items); facts["utf16_strings"] = len(utf_items)
    lines.append("Strings: ASCII=%d UTF-16LE=%d" % (len(ascii_items), len(utf_items)))
    groups={"urls":[],"paths":[],"format_strings":[],"versions":[],"errors":[],"other":[]}
    base64_count=0
    for off,text in items:
        if re.fullmatch(r"[A-Za-z0-9+/=_-]{40,}", text) or re.fullmatch(r"[0-9a-fA-F]{40,}", text):
            base64_count += 1; display="%s... (length %d)" % (text[:6],len(text)); groups["other"].append((off,display)); continue
        low=text.lower()
        if re.search(r"https?://|ftp://|www\\.",low): key="urls"
        elif re.search(r"(?:[A-Za-z]:[\\/]|^/|\\.\\w{1,5}/)",text): key="paths"
        elif "%s" in text or "%d" in text or "%x" in text or "{}" in text: key="format_strings"
        elif re.search(r"(?:v?\d+\.\d+(?:\.\d+)?|build\s*\d+)",low): key="versions"
        elif re.search(r"error|failed|invalid|cannot|unable|fatal",low): key="errors"
        else: key="other"
        groups[key].append((off,text))
    facts["long_encoded_strings"] = base64_count
    for key in ("urls","paths","format_strings","versions","errors","other"):
        labels = {"urls": "URLs", "paths": "Paths", "format_strings": "Format strings",
                  "versions": "Versions", "errors": "Errors", "other": "Other"}
        lines.append(labels[key] + ":")
        for off,text in groups[key][:maximum]: lines.append("  0x%x: %s" % (off,text))

def _hex_dump(data, spec, lines):
    try:
        off_s, length_s = spec.split(":", 1)
        off = _offset(off_s); length = min(_offset(length_s), 512)
        if off < 0: raise ValueError("negative offset")
        chunk=data[off:off+length]; lines.append("Hex 0x%x:%d:" % (off,length))
        for i in range(0, len(chunk), 16):
            row = chunk[i:i + 16]
            hexes = " ".join("%02x" % x for x in row)
            ascii_text = "".join(chr(x) if 32 <= x < 127 else "." for x in row)
            lines.append("%08x  %-47s  %s" % (off + i, hexes, ascii_text))
    except (ValueError, TypeError) as error: lines.append("ERROR: invalid hex option: " + str(error))

def _at(data, spec, lines):
    try:
        off = _offset(spec); lines.append("At 0x%x:" % off)
        for endian,name in (("<","little"),(">","big")):
            vals=[]
            for fmt,label in (("B","u8"),("H","u16"),("I","u32"),("Q","u64"),("i","i32"),("f","f32"),("d","f64")):
                try: vals.append("%s=%s" % (label, _u(data,off,fmt,endian)))
                except ValueError: vals.append("%s=<truncated>" % label)
            lines.append("  %s: %s" % (name, ", ".join(vals)))
    except (ValueError, TypeError) as error: lines.append("ERROR: invalid at option: " + str(error))

def view(path, opts=None):
    opts = opts if hasattr(opts, "get") else {}
    try:
        budget = max(0, int(opts.get("budget", 8000)))
        minimum = max(1, int(opts.get("strings_min", 5)))
        maximum = max(1, int(opts.get("max_strings", 40)))
        block = max(1, int(opts.get("block", 4096)))
    except (TypeError, ValueError):
        budget, minimum, maximum, block = 8000, 5, 40, 4096
    result={"ok":False,"path":str(path),"size":0,"sha256":"","kind":"data","facts":{},"text":""}; lines=[]
    try:
        with open(path,"rb") as stream: data=stream.read()
    except (OSError,TypeError) as error:
        result["text"]="ERROR: " + str(error); return result
    result.update(size=len(data), sha256=hashlib.sha256(data).hexdigest(), kind=_kind(data))
    facts = result["facts"]
    lines += ["Path: " + str(path),"Size: %d bytes" % len(data),"SHA-256: " + result["sha256"],"Kind: " + result["kind"]]
    lines.append("Entropy: %.2f" % _entropy(data))
    hot = [(i * block, min((i + 1) * block, len(data)))
           for i in range((len(data) + block - 1) // block)
           if _entropy(data[i * block:min((i + 1) * block, len(data))]) >= 7.5]
    lines.append("High-entropy blocks: %d; compressed or encrypted" % len(hot))
    lines.append("Ranges: " + ", ".join("0x%x-0x%x" % r for r in _ranges(hot)))
    facts["entropy"] = round(_entropy(data),2); facts["high_entropy_blocks"] = len(hot); facts["high_entropy_ranges"] = _ranges(hot)
    try:
        if result["kind"]=="elf": _elf(data,facts,lines)
        elif result["kind"]=="pe": _pe(data,facts,lines)
        elif result["kind"]=="zip": _zip(data,facts,lines)
    except (ValueError, IndexError, struct.error) as error: lines.append("ERROR: %s" % error)
    _strings(data,minimum,maximum,facts,lines)
    if opts.get("hex") is not None: _hex_dump(data,opts.get("hex"),lines)
    if opts.get("at") is not None: _at(data,opts.get("at"),lines)
    output=[]; used=0; truncated=False
    for line in lines:
        extra=len(line)+(1 if output else 0)
        if used+extra>budget: truncated=True; break
        output.append(line); used+=extra
    if truncated:
        marker = "... truncated"
        if budget >= len(marker):
            output.append(marker[:max(0, budget - used)])
    result["text"] = "\n".join(output)[:budget]
    result["ok"] = not any(line.startswith("ERROR:") for line in lines)
    return result
