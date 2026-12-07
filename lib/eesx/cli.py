"""Command line for the EES team tools. Python 3.8+, stdlib only.

    ees check <kind> <file> [options]   deterministic gate for one deliverable (exit 0 pass, 1 fail, 2 usage)
    ees pack <file or folder>           short outline of a large file, with line numbers
    ees binview <file>                  static triage of an unknown binary (never runs it)
    ees cad writer --out FILE           drop a standalone DXF writer into the project
    ees team [name]                     the six teams: skills, tools and gates
    ees harness [list|status|add|remove]  adapters for other coding agents
"""
import argparse
import importlib
import json
import os
import sys

from eesx.core import Report

KINDS = [
    ("gcode", "eesx.gcode", "check_gcode", "G-code for a 3-axis router: units, feeds, safe rapids, depth, bed limits, arcs, program end"),
    ("dxf", "eesx.dxf", "check_dxf", "DXF for cutting: units, closed contours, duplicates, tiny segments, polygon circles, layers"),
    ("stl", "eesx.stl", "check_stl", "STL mesh: watertight, winding, volume, size"),
    ("web", "eesx.web", "check_web", "one HTML page: structure, labels, contrast, focus, motion, responsive, generated-page signs"),
    ("diagram", "eesx.diagram", "check_diagram", "SVG diagram: overlaps, text fit, required nodes and edges, arrows"),
    ("doc", "eesx.office", "check_doc", "docx, pptx, xlsx, md or pdf: structure, placeholders, formulas, overflow"),
    ("prose", "eesx.prose", "check_prose", "text in English or Indonesian: signs of machine-made writing"),
    ("cite", "eesx.cite", "check_cite", "research report against its evidence ledger or a source folder"),
    ("secrets", "eesx.secrets", "check_secrets", "file or folder: credential-shaped strings"),
]
EXT = {".nc": "gcode", ".tap": "gcode", ".gcode": "gcode", ".ngc": "gcode", ".cnc": "gcode", ".dxf": "dxf", ".stl": "stl",
       ".html": "web", ".htm": "web", ".svg": "diagram", ".docx": "doc", ".pptx": "doc", ".xlsx": "doc", ".pdf": "doc",
       ".md": "doc", ".markdown": "doc"}


def _size(text):
    """'1300x2500' -> (1300.0, 2500.0)."""
    parts = text.lower().replace(",", "x").split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT in millimetres, for example 1300x2500")
    try:
        return (float(parts[0]), float(parts[1]))
    except ValueError:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT in millimetres, for example 1300x2500")


def _csv(text):
    return [x.strip() for x in text.split(",") if x.strip()]


def _machine(name, start):
    """Read a machine profile from cad/machines.json in the project (searched upward from the file)."""
    d = os.path.abspath(start)
    while True:
        p = os.path.join(d, "cad", "machines.json")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as stream:
                    data = json.load(stream)
            except (OSError, ValueError) as e:
                raise SystemExit("ees: cad/machines.json is not valid JSON (%s)" % e)
            machines = data.get("machines") if isinstance(data, dict) else None
            if not isinstance(machines, dict):
                raise SystemExit("ees: cad/machines.json must contain a machines object")
            prof = machines.get(name)
            if not isinstance(prof, dict):
                raise SystemExit("ees: machine '%s' is not in %s (known: %s)" % (
                    name, p, ", ".join(sorted(machines)) or "none"))
            return prof
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    raise SystemExit("ees: no cad/machines.json found above %s. Create it or pass --bed and the limits yourself." % start)


def _check_parser():
    ap = argparse.ArgumentParser(prog="ees check", description="Deterministic gate for one deliverable.")
    ap.add_argument("kind", nargs="?", help="one of: %s, or auto" % ", ".join(k[0] for k in KINDS))
    ap.add_argument("path", nargs="?")
    ap.add_argument("--list", action="store_true", help="list the kinds")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--out", help="also write the JSON report to this file")
    ap.add_argument("--strict", action="store_true", help="exit 1 on WARN rows too")
    g = ap.add_argument_group("gcode, dxf")
    g.add_argument("--machine", help="profile name from cad/machines.json (bed, safe_z, max_depth, max_feed, max_plunge)")
    g.add_argument("--bed", type=_size, help="bed size X by Y in mm, for example 1300x2500")
    g.add_argument("--units", choices=("mm", "inch"))
    g.add_argument("--safe-z", type=float)
    g.add_argument("--max-depth", type=float)
    g.add_argument("--max-feed", type=float)
    g.add_argument("--max-plunge", type=float)
    g.add_argument("--z-max", type=float)
    g.add_argument("--allow-negative", action="store_true")
    g.add_argument("--tol", type=float, help="dxf: join tolerance in mm (default 0.01)")
    g.add_argument("--min-seg", type=float, help="dxf: shortest allowed segment in mm (default 0.05)")
    g.add_argument("--layers", type=_csv, help="dxf: the only layers allowed, comma separated")
    g.add_argument("--allow", type=_csv, help="dxf: extra entity types to accept, comma separated")
    g.add_argument("--clean", action="store_true", help="dxf: strict cut-ready mode; warnings become failures")
    g = ap.add_argument_group("stl")
    g.add_argument("--min-size", type=float)
    g.add_argument("--max-size", type=float)
    g = ap.add_argument_group("web, diagram")
    g.add_argument("--min-contrast", type=float)
    g.add_argument("--max-fonts", type=int)
    g.add_argument("--allow-external", action="store_true")
    g.add_argument("--nodes", type=_csv, help="diagram: node ids that must exist")
    g.add_argument("--edges", type=_csv, help="diagram: edges that must exist, written A->B")
    g = ap.add_argument_group("doc, prose, cite, secrets")
    g.add_argument("--recalc", action="store_true", help="xlsx: recalculate a copy with LibreOffice and compare")
    g.add_argument("--max-words", type=int, help="pptx: most words on one slide (default 90)")
    g.add_argument("--min-font", type=float, help="pptx: smallest font in points (default 12); diagram: smallest font")
    g.add_argument("--lang", choices=("en", "id"))
    g.add_argument("--ledger", help="cite: path of the evidence ledger (default EVIDENCE.md next to the report)")
    g.add_argument("--today", help="cite: date used for the staleness check, YYYY-MM-DD")
    g.add_argument("--sources", help="cite: folder or id list; citations are document ids such as [D02-spec], no ledger")
    g.add_argument("--per-number", dest="per_number", action="store_true",
                   help="cite: fail when a number is not directly followed by its own citation")
    g.add_argument("--exclude", type=_csv, help="secrets: extra glob patterns to skip")
    g.add_argument("--baseline", help="secrets: JSON file with accepted fingerprints")
    return ap


def _opts(kind, a):
    o = {}

    def put(key, val):
        if val is not None and val is not False:
            o[key] = val
    if kind in ("gcode", "dxf") and a.machine:
        prof = _machine(a.machine, os.path.dirname(os.path.abspath(a.path)) or ".")
        for k in ("bed", "safe_z", "max_depth", "max_feed", "max_plunge", "z_max", "units"):
            if prof.get(k) is not None:
                o[k] = tuple(prof[k]) if k == "bed" else prof[k]
    if kind == "gcode":
        for k in ("bed", "units", "safe_z", "max_depth", "max_feed", "max_plunge", "z_max", "allow_negative"):
            put(k, getattr(a, k))
    elif kind == "dxf":
        for k in ("bed", "units", "tol", "min_seg", "layers", "allow", "clean"):
            put(k, getattr(a, k))
        for k in ("safe_z", "max_depth", "max_feed", "max_plunge", "z_max"):
            o.pop(k, None)
    elif kind == "stl":
        put("min_size", a.min_size)
        put("max_size", a.max_size)
    elif kind == "web":
        put("min_contrast", a.min_contrast)
        put("max_fonts", a.max_fonts)
        put("allow_external", a.allow_external)
    elif kind == "diagram":
        put("nodes", a.nodes)
        put("edges", a.edges)
        put("min_font", a.min_font)
    elif kind == "doc":
        put("recalc", a.recalc)
        put("max_words_per_slide", a.max_words)
        put("min_font_pt", a.min_font)
    elif kind == "prose":
        put("lang", a.lang)
        put("strict", a.strict)
    elif kind == "cite":
        put("ledger", a.ledger)
        put("today", a.today)
        put("sources", a.sources)
        put("per_number", a.per_number)
    elif kind == "secrets":
        put("exclude", a.exclude)
        put("baseline", a.baseline)
    return o


def run_check(kind, path, opts):
    """Run one checker and always return a Report (a crash inside a checker becomes a FAIL row)."""
    for name, mod, fn, _ in KINDS:
        if name == kind:
            try:
                return getattr(importlib.import_module(mod), fn)(path, opts)
            except Exception as e:  # a checker must never take the gate down with it
                rep = Report(kind, path)
                rep.fail("crash", "the checker stopped with an internal error; treat the file as not checked",
                         "%s: %s" % (type(e).__name__, e))
                return rep
    raise KeyError(kind)


def cmd_check(argv):
    ap = _check_parser()
    a = ap.parse_args(argv)
    if a.list or not a.kind:
        print("Kinds for `ees check <kind> <file>`:")
        for name, _, _, text in KINDS:
            print("  %-8s %s" % (name, text))
        print("  %-8s %s" % ("auto", "pick the kind from the file extension"))
        print("DXF option: --clean enables strict cut-ready checks (warnings become failures).")
        print("Rows: PASS, FAIL (fix before use), WARN (fix or explain), INFO. Exit code 1 when any FAIL row exists.")
        return 0
    kind, path = a.kind, a.path
    if path is None and os.path.exists(kind):
        kind, path = "auto", kind
    if path is None:
        ap.error("give a file: ees check <kind> <file>")
    if kind == "auto":
        kind = EXT.get(os.path.splitext(path)[1].lower())
        if not kind:
            ap.error("cannot pick a kind for %s; name it: %s" % (path, ", ".join(k[0] for k in KINDS)))
    if kind not in [k[0] for k in KINDS]:
        ap.error("unknown kind '%s' (see ees check --list)" % kind)
    a.path = path
    if not os.path.exists(path):
        sys.stderr.write("ees: %s does not exist\n" % path)
        return 2
    try:
        opts = _opts(kind, a)
    except SystemExit as exc:
        if isinstance(exc.code, str):
            sys.stderr.write(exc.code + "\n")
            return 2
        return int(exc.code or 0)
    rep = run_check(kind, path, opts)
    text = rep.to_json()
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text if a.json else rep.render())
    if rep.count("FAIL"):
        return 1
    return 1 if (a.strict and rep.count("WARN")) else 0


def cmd_pack(argv):
    ap = argparse.ArgumentParser(prog="ees pack", description="Short outline of a large file or folder, with line numbers.")
    ap.add_argument("path")
    ap.add_argument("--grep", help="show only lines that match this regular expression, with context")
    ap.add_argument("--context", type=int, default=1)
    ap.add_argument("--budget", type=int, default=6000, help="most characters to print (default 6000)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    from eesx import pack
    res = pack.pack(a.path, {"grep": a.grep, "context": a.context, "budget": a.budget})
    print(json.dumps(res, indent=1, sort_keys=True, default=str) if a.json else res["text"])
    return 0 if res.get("ok", True) else 1


def cmd_binview(argv):
    ap = argparse.ArgumentParser(prog="ees binview", description="Static triage of an unknown binary. The file is never run.")
    ap.add_argument("path")
    ap.add_argument("--strings-min", type=int, default=5)
    ap.add_argument("--hex", help="hex dump of OFFSET:LENGTH (length at most 512), offset may be 0x...")
    ap.add_argument("--at", help="interpret the bytes at OFFSET as integers and floats")
    ap.add_argument("--budget", type=int, default=8000)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    from eesx import binview
    res = binview.view(a.path, {"strings_min": a.strings_min, "hex": a.hex, "at": a.at, "budget": a.budget})
    print(json.dumps(res, indent=1, sort_keys=True, default=str) if a.json else res["text"])
    return 0 if res.get("ok", True) else 1


def _cad_init(force):
    path = os.path.join(os.getcwd(), "cad", "machines.json")
    if os.path.exists(path) and not force:
        sys.stderr.write("ees: %s already exists; use --force to overwrite\n" % path)
        return 2
    data = {
        "machines": {
            "example-1325": {
                "bed": [1300, 2500],
                "safe_z": 5,
                "max_depth": 18,
                "max_feed": 6000,
                "max_plunge": 1500,
                "z_max": 100,
                "units": "mm",
            }
        },
        "note": "Example values. Replace them with the limits of your own machine before use.",
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=1)
        stream.write("\n")
    print("wrote %s" % path)
    return 0


def cmd_cad(argv):
    ap = argparse.ArgumentParser(prog="ees cad", description="CAD helpers.")
    sub = ap.add_subparsers(dest="what")
    s = sub.add_parser("writer", help="write a standalone DXF writer (no dependencies) into the project")
    s.add_argument("--out", default="tools/dxf_writer.py")
    s = sub.add_parser("init", help="write an example machine profile to cad/machines.json")
    s.add_argument("--force", action="store_true", help="overwrite an existing machine profile")
    a = ap.parse_args(argv)
    if a.what == "init":
        return _cad_init(a.force)
    if a.what != "writer":
        ap.print_help()
        return 2
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dxfw.py")
    body = open(src, encoding="utf-8").read()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Copied by `ees cad writer`. Standalone: Python standard library only. Check every file it writes with\n"
                "# `ees check dxf <file>` and measure the result back from the saved file.\n" + body)
    print("wrote %s (import it with: from dxf_writer import Dxf)" % a.out)
    return 0

def cmd_team(argv, root):
    ap = argparse.ArgumentParser(prog="ees team", description="The six teams of the kit.")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    from eesx import teams
    data = teams.load(root)
    if a.json:
        print(json.dumps(data, indent=1, sort_keys=True))
        return 0
    text, ok = teams.render(data, a.name)
    print(text)
    return 0 if ok else 2


def cmd_harness(argv, root):
    from eesx import harness
    return harness.main(argv, root)


def cmd_worker(argv, root):
    from eesx import worker
    return worker.main(argv, root)


COMMANDS = ("check", "pack", "binview", "cad", "team", "harness", "worker")


def main(argv, root):
    """argv starts with the command word. Returns the process exit code."""
    if not argv:
        sys.stderr.write("ees: give a command: %s\n" % ", ".join(COMMANDS))
        return 2
    cmd, rest = argv[0], list(argv[1:])
    if cmd == "check":
        return cmd_check(rest)
    if cmd == "pack":
        return cmd_pack(rest)
    if cmd == "binview":
        return cmd_binview(rest)
    if cmd == "cad":
        return cmd_cad(rest)
    if cmd == "team":
        return cmd_team(rest, root)
    if cmd == "harness":
        return cmd_harness(rest, root)
    if cmd == "worker":
        return cmd_worker(rest, root)
    sys.stderr.write("ees: unknown command %s\n" % cmd)
    return 2
