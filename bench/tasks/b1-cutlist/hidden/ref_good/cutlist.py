#!/usr/bin/env python3
import argparse, csv, json, math, os, sys

def fail(msg):
    print(msg, file=sys.stderr)
    raise SystemExit(2)

def parse_sheet(text):
    try:
        a = text.lower().split("x")
        if len(a) != 2 or float(a[0]) <= 0 or float(a[1]) <= 0:
            raise ValueError
        return float(a[0]), float(a[1])
    except Exception:
        fail("malformed --sheet")

def read_parts(path, L, W, no_rotate):
    try:
        with open(path, newline="") as f:
            r = csv.DictReader(f)
            if not r.fieldnames or any(x not in r.fieldnames for x in ("name", "length", "width", "qty")):
                fail("missing CSV column")
            out = []
            for row in r:
                try:
                    name = row["name"]
                    if name is None or name == "": raise ValueError
                    l, w = float(row["length"]), float(row["width"])
                    q = int(row["qty"])
                    g = int(row.get("grain", "0") or 0)
                    if not (l > 0 and w > 0 and q >= 1 and g in (0, 1)): raise ValueError
                except Exception:
                    fail("invalid CSV value")
                can = (l <= L and w <= W) or (not no_rotate and g == 0 and w <= L and l <= W)
                if not can: fail("part does not fit sheet")
                for i in range(q): out.append((name, l, w, g, len(out)))
            if not out: fail("empty parts file")
            return out
    except FileNotFoundError:
        fail("parts file not found")

def orient(part, L, W, no_rotate):
    name, l, w, g, _ = part
    if l <= L and w <= W: return l, w, False
    if not no_rotate and g == 0 and w <= L and l <= W: return w, l, True
    fail("part does not fit sheet")

def pack(parts, L, W, kerf, no_rotate):
    # FFD by the long side, with deterministic input order as tie breaker.
    ordered = sorted(parts, key=lambda p: (-max(p[1], p[2]), -min(p[1], p[2]), p[4]))
    sheets = []
    for p in ordered:
        pl, pw, rot = orient(p, L, W, no_rotate)
        placed = False
        for sh in sheets:
            for row in sh["rows"]:
                if row["x"] + pl <= L + 1e-9 and pw <= row["height"] + 1e-9:
                    x, y = row["x"], row["y"]
                    row["x"] += pl + kerf
                    row["height"] = max(row["height"], pw)
                    row["placements"].append({"name": p[0], "x": x, "y": y, "length": pl, "width": pw, "rotated": rot})
                    placed = True
                    break
            if placed: break
            # A new shelf starts after the previous shelf's actual height.
            y = sh["next_y"]
            if y + pw <= W + 1e-9:
                row = {"x": pl + kerf, "y": y, "height": pw,
                    "placements": []}
                row["placements"].append({"name": p[0], "x": 0.0, "y": y, "length": pl, "width": pw, "rotated": rot})
                sh["rows"].append(row)
                sh["next_y"] = y + pw + kerf
                placed = True
                break
        if not placed:
            sh = {"rows": [], "next_y": 0.0}
            placement = {"name": p[0], "x": 0.0, "y": 0.0, "length": pl,
                         "width": pw, "rotated": rot}
            row = {"x": pl + kerf, "y": 0.0, "height": pw,
                   "placements": [placement]}
            sh["rows"].append(row)
            sh["next_y"] = pw + kerf
            sheets.append(sh)
    result = []
    for i, sh in enumerate(sheets, 1):
        ps = []
        for row in sh["rows"]: ps.extend(row["placements"])
        result.append({"index": i, "placements": ps})
    return result

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", required=True)
    ap.add_argument("--sheet", required=True)
    ap.add_argument("--kerf", required=True, type=float)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-rotate", action="store_true")
    args = ap.parse_args(argv)
    if args.kerf < 0 or not math.isfinite(args.kerf): fail("invalid kerf")
    L, W = parse_sheet(args.sheet)
    parts = read_parts(args.parts, L, W, args.no_rotate)
    sheets = pack(parts, L, W, args.kerf, args.no_rotate)
    used = sum(p[1] * p[2] for p in parts)
    waste = round(100 * (1 - used / (len(sheets) * L * W)), 2)
    doc = {"sheet": {"length": L, "width": W}, "kerf": args.kerf, "sheets": sheets,
           "summary": {"sheets": len(sheets), "parts": len(parts), "used_area": used, "waste_pct": waste}}
    try:
        with open(args.out, "w", newline="\n") as f: json.dump(doc, f, sort_keys=True, separators=(",", ":"))
    except OSError as e:
        fail(str(e))
if __name__ == "__main__": main()
