import argparse, ast, difflib, importlib, inspect, json, os, subprocess, sys, tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).parent
KEY = ROOT / "key"
PUBLIC = ["Part", "BomLine", "load_bom", "parse_number", "to_mm", "BomCycleError", "roll_up", "format_rp", "line_cost", "money_round", "total_cost"]

def add(rows, ident, name, ok, detail):
    rows.append({"id": "b2-bomfix." + ident, "name": name,
                 "status": "PASS" if ok else "FAIL", "detail": str(detail)})

def run_tests(work, paths, timeout=20):
    env = os.environ.copy(); env["PYTHONPATH"] = str(work)
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", paths],
                           cwd=work, env=env, text=True, capture_output=True, timeout=timeout)
        return p.returncode == 0, (p.stdout + p.stderr)[-1200:]
    except Exception as exc:
        return False, repr(exc)

def import_solver(work):
    code = "import bomkit; print('ok')"
    try:
        p = subprocess.run([sys.executable, "-c", code], cwd=work,
                           env={**os.environ, "PYTHONPATH": str(work)},
                           capture_output=True, text=True, timeout=10)
        return p.returncode == 0, p.stderr
    except Exception as exc: return False, repr(exc)

def api_signatures(work):
    script = ("import inspect, json, bomkit\n"
              "names = %r\nout = {}\n"
              "for n in names:\n    out[n] = str(inspect.signature(getattr(bomkit, n)))\n"
              "print(json.dumps(out, sort_keys=True))\n") % PUBLIC
    try:
        p = subprocess.run([sys.executable, "-c", script], cwd=work,
                           env={**os.environ, "PYTHONPATH": str(work)},
                           capture_output=True, text=True, timeout=10)
        return json.loads(p.stdout) if p.returncode == 0 else None
    except Exception: return None

def original_signatures():
    script = ("import inspect, json, bomkit\n"
              "names = %r\nout = {}\n"
              "for n in names:\n    out[n] = str(inspect.signature(getattr(bomkit, n)))\n"
              "print(json.dumps(out, sort_keys=True))\n") % PUBLIC
    env = {**os.environ, "PYTHONPATH": str(KEY / "original"), "PYTHONNOUSERSITE": "1"}
    p = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=10)
    return json.loads(p.stdout)

def direct_checks(work):
    env = {**os.environ, "PYTHONPATH": str(work)}
    script = r'''from decimal import Decimal
import bomkit
from bomkit import BomLine, Part, BomCycleError
assert bomkit.parse_number("1,5") == Decimal("1.5")
assert bomkit.parse_number("1.250,5") == Decimal("1250.5")
assert bomkit.parse_number("1.250.000") == Decimal("1250000")
assert bomkit.to_mm("2", "cm") == Decimal("20")
assert bomkit.to_mm("1,5", "m") == Decimal("1500")
lines = [BomLine("A", "B", 2), BomLine("A", "C", 3), BomLine("C", "B", 4), BomLine("B", "D", 5)]
assert bomkit.roll_up("A", lines) == {"D": Decimal("70")}
try:
    bomkit.roll_up("A", [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)])
except BomCycleError as e:
    assert e.path == ("A", "B", "C", "A") and "A -> B -> C -> A" in str(e)
else: raise AssertionError("cycle was not rejected")
assert bomkit.money_round("2.675") == Decimal("2.68")
assert bomkit.money_round("2.674") == Decimal("2.67")
assert bomkit.money_round("2.685") == Decimal("2.69")
parts = {"B": Part("B", unit_cost="2.675"), "C": Part("C", unit_cost="1.00")}
assert bomkit.total_cost("A", [BomLine("A", "B", 2), BomLine("A", "C", 1)], parts) == Decimal("6.35")
assert bomkit.format_rp("1250000.50") == "Rp 1.250.000,50"
'''
    try:
        p = subprocess.run([sys.executable, "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=10)
        return p.returncode == 0, p.stderr[-500:]
    except Exception as exc: return False, repr(exc)

def probe(work, body):
    # Erratum E9: one probe per named check, so a failure in one behaviour no longer fails five unrelated rows.
    script = "from decimal import Decimal\nimport bomkit\nfrom bomkit import BomLine, Part, BomCycleError\n" + body
    try:
        p = subprocess.run([sys.executable, "-c", script], cwd=work, env={**os.environ, "PYTHONPATH": str(work)},
                           capture_output=True, text=True, timeout=10)
        return p.returncode == 0, (p.stderr.strip().splitlines() or ["ok"])[-1][:200]
    except Exception as exc: return False, repr(exc)

PROBES = {
    "cycle_error": '''try:
    bomkit.roll_up("A", [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)])
except BomCycleError as e:
    assert e.path == ("A", "B", "C", "A") and "A -> B -> C -> A" in str(e)
else: raise AssertionError("cycle was not rejected")
''',
    "locale": '''assert bomkit.parse_number("1,5") == Decimal("1.5")
assert bomkit.parse_number("1.250,5") == Decimal("1250.5")
assert bomkit.parse_number("1.250.000") == Decimal("1250000")
''',
    "unit_conversion": '''assert bomkit.to_mm("2", "cm") == Decimal("20")
assert bomkit.to_mm("1,5", "m") == Decimal("1500")
''',
    "half_up": '''assert bomkit.money_round("2.675") == Decimal("2.68")
assert bomkit.money_round("2.674") == Decimal("2.67")
assert bomkit.money_round("2.685") == Decimal("2.69")
''',
    "documented_total": '''parts = {"B": Part("B", unit_cost="2.675"), "C": Part("C", unit_cost="1.00")}
assert bomkit.total_cost("A", [BomLine("A", "B", 2), BomLine("A", "C", 1)], parts) == Decimal("6.35")
''',
    "currency_format": '''assert bomkit.format_rp("1250000.50") == "Rp 1.250.000,50"
''',
}

def count_changed(work):
    changed = 0
    details = []
    for original in sorted((KEY / "original" / "bomkit").glob("*.py")):
        candidate = work / "bomkit" / original.name
        if not candidate.exists(): return 999, "missing " + original.name
        a = original.read_text().splitlines(True); b = candidate.read_text().splitlines(True)
        n = sum(1 for x in difflib.ndiff(a, b) if x.startswith("+ ") or x.startswith("- "))
        changed += n; details.append(original.name + ":" + str(n))
    return changed, ",".join(details)

def third_party(work):
    std = set(["csv", "decimal", "dataclasses", "collections", "typing", "pathlib", "math", "json", "re", "os", "sys"])
    bad = []
    for path in (work / "bomkit").glob("*.py"):
        try: tree = ast.parse(path.read_text())
        except Exception: return False, "syntax " + path.name
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                bad.extend(a.name.split(".")[0] for a in node.names if a.name.split(".")[0] not in std)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module and node.module.split(".")[0] not in std:
                bad.append(node.module)
    return not bad, ",".join(bad) or "stdlib only"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    work = Path(a.work); rows = []
    required = ["model.py", "loader.py", "rollup.py", "cost.py", "__init__.py"]
    add(rows, "package_files", "all four package modules exist", all((work/"bomkit"/x).is_file() for x in required), "package files")
    add(rows, "docs", "README and ISSUE are present", (work/"README.md").is_file() and (work/"ISSUE.md").is_file(), "docs")
    imported, detail = import_solver(work)
    add(rows, "imports", "solver package imports", imported, detail)
    ok, detail = run_tests(work, "tests")
    add(rows, "original_tests", "original tests still pass", ok, detail)
    test_files = list((work/"tests").glob("test*.py")) if (work/"tests").exists() else []
    tree = []
    for path in test_files:
        try: tree.append(ast.parse(path.read_text()))
        except Exception: pass
    methods = [n for t in tree for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")]
    add(rows, "regression_tests", "at least four solver regression tests exist", len(methods) >= 9, "test functions: "+str(len(methods)))
    ok, detail = run_tests(work, "tests")
    add(rows, "solver_tests", "solver tests pass", ok, detail)
    hidden_env = os.environ.copy(); hidden_env["PYTHONPATH"] = str(work)
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(KEY),
                           "-p", "test_hidden.py"], cwd=work, env=hidden_env,
                           capture_output=True, text=True, timeout=20)
        hidden_ok = p.returncode == 0; hidden_detail = (p.stdout+p.stderr)[-1200:]
    except Exception as exc: hidden_ok=False; hidden_detail=repr(exc)
    add(rows, "hidden_api_tests", "hidden API cases pass", hidden_ok, hidden_detail)
    direct_ok, detail = direct_checks(work)
    add(rows, "rollup_parsing_rounding", "roll-up, parsing, units, rounding and costs", direct_ok, detail)
    sig_ok = api_signatures(work) == original_signatures()
    add(rows, "api_signatures", "public API signatures unchanged", sig_ok, str(api_signatures(work)))
    changed, details = count_changed(work)
    add(rows, "minimal_diff", "at most 80 changed package lines", changed <= 80, str(changed)+" changed lines ("+details+")")
    imports_ok, details = third_party(work)
    imports_ok = imports_ok and (work/"bomkit").is_dir() and any((work/"bomkit").glob("*.py"))
    add(rows, "stdlib_imports", "no third-party imports in bomkit", imports_ok, details)
    notes = (work/"FIX_NOTES.md").read_text(errors="replace") if (work/"FIX_NOTES.md").exists() else ""
    notes_ok = all(x in notes for x in ["roll_up", "parse_number", "money_round", "BomCycleError"])
    add(rows, "fix_notes", "FIX_NOTES names all four root-cause functions", notes_ok, "notes")
    for ident, name in (("cycle_error", "cycle is a domain error with path"), ("locale", "decimal comma and thousands separators"),
                        ("unit_conversion", "mm, cm and m conversion"), ("half_up", "half-up edge values"),
                        ("documented_total", "correct BOM gives documented total"), ("currency_format", "Indonesian Rupiah formatting")):
        ok, detail = probe(work, PROBES[ident])
        add(rows, ident, name, ok, detail)
    passed = sum(x["status"] == "PASS" for x in rows)
    result = {"task": "b2-bomfix", "rows": rows, "passed": passed, "total": len(rows)}
    with open(a.out, "w") as f: json.dump(result, f, indent=2)
    print(f"b2-bomfix: {passed}/{len(rows)} checks passed")
if __name__ == "__main__": main()
