import argparse, csv, json, math, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).parent
KEY = ROOT / "key"
VALID = ["rotation", "kerf", "grain", "norotate", "many", "single", "mixed"]
# Erratum E8: grain 2 is not in the list of invalid inputs of the task statement, so bad_grain is not tested.
INVALID = ["bad_missing", "bad_nonnum", "bad_qty", "bad_fit", "bad_empty", "bad_sheet"]

def row(rows, ident, name, ok, detail):
    rows.append({"id": "b1-cutlist." + ident, "name": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)})

def read_expected(path):
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        ans = []
        for z in r:
            try:
                for _ in range(int(z["qty"])):
                    ans.append((z["name"], float(z["length"]), float(z["width"]), int(z.get("grain", "0") or 0)))
            except Exception:
                pass
        return ans

def run(solver, key, sheet, kerf, no_rotate=False):
    td = tempfile.mkdtemp(prefix="cutlist-check-")
    out = Path(td) / "plan.json"
    cmd = [sys.executable, str(solver / "cutlist.py"), "--parts", str(KEY / (key + ".csv")),
           "--sheet", sheet, "--kerf", str(kerf), "--out", str(out)]
    if no_rotate: cmd.append("--no-rotate")
    p = subprocess.run(cmd, cwd=solver, text=True, capture_output=True, timeout=20)
    data = None
    if out.exists():
        try:
            with open(out) as f: data = json.load(f)
        except Exception: pass
    return p, data, out

def geometry(data, expected, L, W, kerf, no_rotate=False):
    if not isinstance(data, dict) or not isinstance(data.get("sheets"), list): return False, "schema"
    seen = []
    for sh in data["sheets"]:
        if not isinstance(sh, dict) or not isinstance(sh.get("placements"), list): return False, "bad sheet"
        ps = sh["placements"]
        for p in ps:
            try:
                for k in ("x", "y", "length", "width"): assert math.isfinite(float(p[k]))
                x, y, l, w = map(float, (p["x"], p["y"], p["length"], p["width"]))
                assert x >= -1e-7 and y >= -1e-7 and x + l <= L + 1e-7 and y + w <= W + 1e-7
                assert l >= 0 and w >= 0 and isinstance(p["rotated"], bool)
                seen.append((p, x, y, l, w))
            except Exception: return False, "placement bounds/types"
        for i, a in enumerate(ps):
            for b in ps[i + 1:]:
                ax, ay, al, aw = float(a["x"]), float(a["y"]), float(a["length"]), float(a["width"])
                bx, by, bl, bw = float(b["x"]), float(b["y"]), float(b["length"]), float(b["width"])
                separate = (ax + al + kerf <= bx + 1e-7 or bx + bl + kerf <= ax + 1e-7
                             or ay + aw + kerf <= by + 1e-7 or by + bw + kerf <= ay + 1e-7)
                if not separate: return False, "kerf overlap"
    if len(seen) != len(expected): return False, "instance count"
    remaining = list(expected)
    for p, x, y, l, w in seen:
        hit = None
        for i, (name, el, ew, grain) in enumerate(remaining):
            dims_ok = ((abs(l-el) < 1e-6 and abs(w-ew) < 1e-6 and not p["rotated"])
                       or (abs(l-ew) < 1e-6 and abs(w-el) < 1e-6 and p["rotated"]))
            if p.get("name") == name and dims_ok:
                if p["rotated"] and (no_rotate or grain == 1): return False, "forbidden rotation"
                hit = i; break
        if hit is None: return False, "wrong dimensions/name/flag"
        remaining.pop(hit)
    return (not remaining), "ok" if not remaining else "missing"

def summary_ok(data, expected, L, W, kerf):
    try:
        s = data["summary"]
        ns = len(data["sheets"])
        used = sum(a*b for _, a, b, _ in expected)
        return (s["sheets"] == ns and s["parts"] == len(expected)
                and abs(float(s["used_area"]) - used) < 1e-5
                and abs(float(s["waste_pct"]) - round(100 * (1 - used / (ns * L * W)), 2)) < 1e-8)
    except Exception: return False

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    solver = Path(a.work); rows = []
    row(rows, "file", "cutlist.py exists", (solver/"cutlist.py").is_file(), "file check")
    readme = (solver/"README.md").read_text(errors="replace") if (solver/"README.md").exists() else ""
    row(rows, "readme_flags", "README documents all flags",
        all(x in readme for x in ["--parts", "--sheet", "--kerf", "--out", "--no-rotate"]), "flags")
    try:
        p = subprocess.run([sys.executable, str(solver/"cutlist.py"), "--help"], cwd=solver, capture_output=True, text=True, timeout=20)
        ok = p.returncode == 0 and all(x in p.stdout for x in ["--parts", "--sheet", "--kerf", "--out", "--no-rotate"])
    except Exception as e: ok = False
    row(rows, "help", "--help works", ok, "help invocation")
    configs = {"rotation": ("1200x1000", 3, False), "kerf": ("1000x500", 4, False),
               "grain": ("1000x700", 3, False), "norotate": ("1000x500", 3, True),
               "many": ("1000x1000", 2, False), "single": ("500x500", 3, False),
               "mixed": ("1000x700", 5, False)}
    records = {}
    all_run = True
    for k in VALID:
        try: records[k] = run(solver, k, *configs[k]); all_run &= records[k][0].returncode == 0 and records[k][1] is not None
        except Exception: all_run = False
    row(rows, "valid_runs", "all valid inputs run", all_run, "valid input executions")
    all_geom = True
    for k in VALID:
        if k not in records or records[k][1] is None: all_geom = False; continue
        L, W = map(float, configs[k][0].split("x"))
        ok, why = geometry(records[k][1], read_expected(KEY / (k + ".csv")),
                           L, W, configs[k][1], configs[k][2])
        all_geom &= ok
    row(rows, "geometry", "placements satisfy geometry and instance rules", all_geom, "independent geometry validation")
    summaries_ok = bool(records) and all(
        k in records and records[k][1] is not None and
        summary_ok(records[k][1], read_expected(KEY / (k + ".csv")),
                   *map(float, configs[k][0].split("x")), configs[k][1]) for k in VALID)
    row(rows, "summaries", "summaries are consistent", summaries_ok, "summary validation")
    # Dedicated traps make failures easy to diagnose.
    rotation_ok = records.get("rotation", (None, None))[1] is not None and any(
        p["rotated"] for s in records["rotation"][1]["sheets"] for p in s["placements"])
    row(rows, "rotation_case", "rotation-needed input is rotated", rotation_ok, "rotation")
    kerf_data = records.get("kerf", (None, None))[1]
    # Erratum E7: the statement asks for "at least the kerf" and allows max(LB + 1, ceil(1.5 * LB)) = 2 sheets here.
    # The old check demanded one sheet with the second part at exactly x = 502.
    kerf_ok = kerf_data is not None
    if kerf_ok:
        try:
            kerf_ok = (geometry(kerf_data, read_expected(KEY / "kerf.csv"), 1000.0, 500.0, 4)[0]
                       and len(kerf_data["sheets"]) <= 2)
        except Exception: kerf_ok = False
    row(rows, "kerf_case", "kerf-critical input keeps at least the kerf within the stated sheet limit", kerf_ok, "kerf")
    grain_data = records.get("grain", (None, None))[1]
    grain_ok = grain_data is not None and any(
        p["name"] == "long" and not p["rotated"]
        for s in grain_data["sheets"] for p in s["placements"])
    row(rows, "grain_case", "grain-locked part is not rotated", grain_ok, "grain")
    no_rotate_data = records.get("norotate", (None, None))[1]
    no_rotate_ok = no_rotate_data is not None and all(
        not p["rotated"] for s in no_rotate_data["sheets"] for p in s["placements"])
    row(rows, "no_rotate_case", "--no-rotate is honored", no_rotate_ok, "no rotate")
    many_data = records.get("many", (None, None))[1]
    many_ok = many_data is not None and many_data["summary"]["parts"] == 200
    row(rows, "many_case", "200 instances are preserved", many_ok, "many")
    single_data = records.get("single", (None, None))[1]
    single_ok = single_data is not None and single_data["summary"]["parts"] == 1
    row(rows, "single_case", "single part is preserved", single_ok, "single")
    eff = True; details = []
    for k in VALID:
        d = records.get(k, (None, None))[1]
        if d is None: eff = False; continue
        ex = read_expected(KEY / (k + ".csv"))
        L, W = map(float, configs[k][0].split("x"))
        lb = math.ceil(sum(x[1] * x[2] for x in ex) / (L * W) - 1e-12)
        lim = max(lb + 1, math.ceil(1.5 * lb))
        good = len(d["sheets"]) <= lim
        eff &= good
        details.append(k + ":" + str(len(d["sheets"])) + "/" + str(lim))
    row(rows, "efficiency", "sheet efficiency limit", eff, ",".join(details))
    deterministic = True
    for k in VALID:
        try:
            p2, d2, o2 = run(solver, k, *configs[k])
            p1, d1, o1 = records[k]
            deterministic &= p1.returncode == p2.returncode and o1.read_bytes() == o2.read_bytes()
        except Exception: deterministic = False
    row(rows, "deterministic", "repeat output is byte-identical", deterministic, "two runs")
    invalid_ok = (solver/"cutlist.py").is_file(); invalid_details = []
    for k in INVALID:
        td = tempfile.mkdtemp(prefix="cutlist-invalid-"); out = Path(td)/"plan.json"; sheet = "not-a-sheet" if k == "bad_sheet" else "1000x1000"
        try:
            p = subprocess.run([sys.executable, str(solver / "cutlist.py"),
                "--parts", str(KEY / (k + ".csv")), "--sheet", sheet,
                "--kerf", "3", "--out", str(out)], cwd=solver,
                capture_output=True, text=True, timeout=20)
            good = p.returncode == 2 and bool(p.stderr.strip()) and not out.exists(); invalid_ok &= good; invalid_details.append(k+":"+str(good))
        except Exception: invalid_ok = False
    row(rows, "invalid", "all invalid inputs reject safely", invalid_ok, ",".join(invalid_details))
    schema_ok = bool(records) and all(
        isinstance(records.get(k, (None, None))[1], dict) and
        all(x in records[k][1] for x in ["sheet", "kerf", "sheets", "summary"])
        for k in VALID)
    row(rows, "json_schema", "JSON has required top-level sections", schema_ok, "schema")
    indexes_ok = bool(records) and all(
        k in records and records[k][1] is not None and
        all(sh.get("index") == i + 1 for i, sh in enumerate(records[k][1]["sheets"]))
        for k in VALID)
    row(rows, "sheet_indexes", "sheet indexes are one-based and sequential", indexes_ok, "indexes")
    area_ok = bool(records) and all(
        records.get(k, (None, None))[1] is not None and
        abs(float(records[k][1]["summary"]["used_area"]) -
            sum(x[1] * x[2] for x in read_expected(KEY / (k + ".csv")))) < 1e-5
        for k in VALID)
    row(rows, "used_area", "used_area equals the part area", area_ok, "area")
    passed = sum(x["status"] == "PASS" for x in rows)
    result = {"task": "b1-cutlist", "rows": rows, "passed": passed, "total": len(rows)}
    with open(a.out, "w") as f: json.dump(result, f, indent=2)
    print(f"b1-cutlist: {passed}/{len(rows)} checks passed")
if __name__ == "__main__": main()
