#!/usr/bin/env python3
"""EES team benchmark (layer L8): checker self test, working folders, collection and scoring.

  bench.py selftest [--out FILE]                      every checker against its reference solutions
  bench.py open --run ID --label FIRST --solver TEXT  start a run: store the rule hash and the kit hash
  bench.py prepare --arena DIR --arm A|B              one working folder per task (arm A gets `ees init`)
  bench.py collect --arena DIR --run ID --arm A|B     store what the solver produced in results/<run>/<arm>/
  bench.py score [--run ID] [--record] [--out FILE] [--summary FILE]
                                                      run the hidden checkers on stored output, write L8 rows

The rule is in RULES.md. Checkers run on a temporary copy, so stored output is never changed.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP_DIRS = (".claude", ".ees", "__pycache__", ".git")
KIT_PARTS = ("bin", "lib/eesx", "kit", "teams")
GROUP_KIT_CHECKER = ("d1-landing", "d2-diagram", "k1-plate", "k2-dxfclean", "k3-gcode")
BAR = 0.90
MARGIN = 1


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def tree(base):
    """{relative path: sha256} for every file below base, without caches and kit state folders."""
    out = {}
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name.endswith(".pyc"):
                continue
            full = os.path.join(root, name)
            out[os.path.relpath(full, base).replace(os.sep, "/")] = sha_file(full)
    return out


def kit_hash(root):
    h = hashlib.sha256()
    for part in KIT_PARTS:
        base = os.path.join(root, part)
        for rel, digest in sorted(tree(base).items()):
            h.update(("%s/%s %s\n" % (part, rel, digest)).encode("utf-8"))
    return h.hexdigest()


def kit_files(root):
    """{part/relative path: sha256} of the kit parts that a solver can use."""
    return {"%s/%s" % (part, rel): digest for part in KIT_PARTS for rel, digest in tree(os.path.join(root, part)).items()}


def recorded_rows(rec):
    """(rows passed, checks passed by arm A, by arm B, checks in total) from the recorded numbers of a run."""
    a, b = rec.get("A") or {}, rec.get("B") or {}
    rows = sum((a[t][1] > 0 and a[t][0] / a[t][1] >= BAR) + (a[t][1] > 0 and t in b and a[t][0] >= b[t][0] - MARGIN) for t in a)
    return rows, sum(v[0] for v in a.values()), sum(v[0] for v in b.values()), sum(v[1] for v in a.values())


def task_ids(tasks_dir):
    return sorted(d for d in os.listdir(tasks_dir) if os.path.isfile(os.path.join(tasks_dir, d, "hidden", "check.py")))


def run_checker(tasks_dir, task, work, lib, name="check.py"):
    """Run one hidden checker on a copy of `work`. Returns {"passed", "total", "rows"} or {"error"}.

    name is check.py (the current checker) or check_orig.py (the checker as it was before the errata)."""
    hidden = os.path.join(tasks_dir, task, "hidden")
    tmp = tempfile.mkdtemp(prefix="ees-bench-")
    try:
        copy = os.path.join(tmp, "work")
        if os.path.isdir(work):
            shutil.copytree(work, copy)
        else:
            os.makedirs(copy)
        out = os.path.join(tmp, "rows.json")
        env = dict(os.environ, EES_LIB=lib, PYTHONDONTWRITEBYTECODE="1")
        try:
            subprocess.run([sys.executable, os.path.join(hidden, name), "--work", copy, "--out", out],
                           cwd=hidden, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
            with open(out, encoding="utf-8") as f:
                data = json.load(f)
            return {"passed": int(data.get("passed", 0)), "total": int(data.get("total", 0)), "rows": data.get("rows", [])}
        except subprocess.TimeoutExpired:
            return {"error": "checker timed out", "passed": 0, "total": 0, "rows": []}
        except (OSError, ValueError) as e:
            return {"error": "checker gave no result (%s)" % e, "passed": 0, "total": 0, "rows": []}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def selftest(tasks_dir, lib):
    out = []
    for task in task_ids(tasks_dir):
        hidden = os.path.join(tasks_dir, task, "hidden")
        empty = tempfile.mkdtemp(prefix="ees-bench-empty-")
        try:
            res = {k: run_checker(tasks_dir, task, p, lib) for k, p in (
                ("good", os.path.join(hidden, "ref_good")), ("bad", os.path.join(hidden, "ref_bad")), ("empty", empty))}
        finally:
            shutil.rmtree(empty, ignore_errors=True)
        g, b, e = res["good"], res["bad"], res["empty"]
        valid = (g["total"] > 0 and g["passed"] == g["total"] and b["total"] == g["total"]
                 and b["passed"] <= 0.7 * b["total"] and e["passed"] == 0 and e["total"] == g["total"])
        out.append({"task": task, "good": [g["passed"], g["total"]], "bad": [b["passed"], b["total"]],
                    "empty": [e["passed"], e["total"]], "valid": bool(valid)})
    return out


def manifest_path(results, run):
    return os.path.join(results, run, "MANIFEST.json")


def load_manifest(results, run):
    with open(manifest_path(results, run), encoding="utf-8") as f:
        return json.load(f)


def save_manifest(results, run, data):
    os.makedirs(os.path.join(results, run), exist_ok=True)
    with open(manifest_path(results, run), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")


def latest_run(results):
    marker = os.path.join(results, "LATEST")
    if os.path.isfile(marker):
        with open(marker, encoding="utf-8") as f:
            return f.read().strip()
    return None


def cmd_selftest(a):
    res = selftest(a.tasks, a.lib)
    for r in res:
        print("%-13s good %d/%d  bad %d/%d  empty %d/%d  %s" % (
            r["task"], r["good"][0], r["good"][1], r["bad"][0], r["bad"][1], r["empty"][0], r["empty"][1],
            "VALID" if r["valid"] else "INVALID"))
    print("valid: %d of %d" % (sum(r["valid"] for r in res), len(res)))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
            f.write("\n")
    return 0 if res and all(r["valid"] for r in res) else 1


def cmd_open(a):
    if os.path.exists(manifest_path(a.results, a.run)):
        print("bench: run %s already exists" % a.run, file=sys.stderr)
        return 1
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        version = f.read().strip()
    tasks = task_ids(a.tasks) if os.path.isdir(a.tasks) else []
    data = {"run": a.run, "label": a.label, "opened": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "rules_sha256": sha_file(os.path.join(HERE, "RULES.md")),
            "kit": {"version": version, "tree_sha256": kit_hash(ROOT), "files": kit_files(ROOT)},
            "checkers": {t: sha_file(os.path.join(a.tasks, t, "hidden", "check.py")) for t in tasks},
            "solver": a.solver, "tasks": tasks, "arms": {}, "recorded": {}, "notes": []}
    save_manifest(a.results, a.run, data)
    print("opened run %s (rules %s, kit %s)" % (a.run, data["rules_sha256"][:12], data["kit"]["tree_sha256"][:12]))
    return 0


def cmd_prepare(a):
    made = []
    for task in sorted(os.listdir(a.public)):
        src = os.path.join(a.public, task)
        if not os.path.isfile(os.path.join(src, "task.md")):
            continue
        dst = os.path.join(a.arena, a.arm, task)
        if os.path.exists(dst):
            print("bench: %s exists, skipped" % dst, file=sys.stderr)
            continue
        shutil.copytree(src, dst)
        if a.arm == "A":
            r = subprocess.run([sys.executable, os.path.join(a.kit, "bin", "ees"), "init", dst],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                print("bench: ees init failed in %s\n%s" % (dst, r.stdout.decode("utf-8", "replace")), file=sys.stderr)
                return 1
        state = os.path.join(a.arena, ".pristine", a.arm)
        os.makedirs(state, exist_ok=True)
        with open(os.path.join(state, task + ".json"), "w", encoding="utf-8") as f:
            json.dump(tree(dst), f, indent=1, sort_keys=True)
        made.append(task)
    print("prepared arm %s: %d folders in %s" % (a.arm, len(made), os.path.join(a.arena, a.arm)))
    return 0


def cmd_collect(a):
    data = load_manifest(a.results, a.run)
    info = {}
    for task in sorted(os.listdir(os.path.join(a.arena, a.arm))):
        work = os.path.join(a.arena, a.arm, task)
        pristine_file = os.path.join(a.arena, ".pristine", a.arm, task + ".json")
        if not os.path.isdir(work) or not os.path.isfile(pristine_file):
            continue
        with open(pristine_file, encoding="utf-8") as f:
            pristine = json.load(f)
        dst = os.path.join(a.results, a.run, a.arm, task)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        os.makedirs(dst)
        n = size = 0
        skipped = []
        for rel, digest in sorted(tree(work).items()):
            if pristine.get(rel) == digest:
                continue
            full = os.path.join(work, rel)
            if os.path.getsize(full) > a.max_bytes:
                skipped.append(rel)
                continue
            target = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(full, target)
            n += 1
            size += os.path.getsize(full)
        info[task] = {"files": n, "bytes": size, "skipped_large": skipped}
        print("%s %-13s %3d files %8d bytes%s" % (a.arm, task, n, size, "  skipped: " + ", ".join(skipped) if skipped else ""))
    data.setdefault("arms", {}).setdefault(a.arm, {}).setdefault("collected", {}).update(info)
    save_manifest(a.results, a.run, data)
    return 0


def rebuild_work(tasks_dir, results, run, arm, task, tmp):
    """Working folder as the solver left it: the public part of the task with the stored output on top."""
    work = os.path.join(tmp, arm + "-" + task)
    shutil.copytree(os.path.join(tasks_dir, task, "public"), work)
    stored = os.path.join(results, run, arm, task)
    for rel in tree(stored) if os.path.isdir(stored) else {}:
        target = os.path.join(work, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(stored, rel), target)
    return work


def row(rid, name, status, detail, critical=0):
    return {"id": rid, "layer": "L8", "name": name, "status": status, "critical": critical, "detail": detail}


def cmd_score(a):
    run = a.run or latest_run(a.results)
    rows = []
    if not run or not os.path.isfile(manifest_path(a.results, run)):
        rows.append(row("L8.integrity.complete", "A recorded benchmark run exists", "FAIL", "no run found in %s" % a.results, 1))
        return finish(a, rows, None, None, None)
    data = load_manifest(a.results, run)
    tasks = task_ids(a.tasks)
    now = {"A": {}, "B": {}}
    raw = {"A": {}, "B": {}}
    tmp = tempfile.mkdtemp(prefix="ees-bench-score-")
    try:
        for arm in ("A", "B"):
            for task in tasks:
                work = rebuild_work(a.tasks, a.results, run, arm, task, tmp)
                res = run_checker(a.tasks, task, work, a.lib)
                now[arm][task] = res
                if os.path.isfile(os.path.join(a.tasks, task, "hidden", "check_orig.py")):
                    old = run_checker(a.tasks, task, work, a.lib, "check_orig.py")
                    raw[arm][task] = [old["passed"], old["total"]]
                else:
                    raw[arm][task] = [res["passed"], res["total"]]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if a.record:
        data["recorded_raw"] = raw
        data["recorded"] = {arm: {t: [now[arm][t]["passed"], now[arm][t]["total"]] for t in tasks} for arm in now}
        for arm in now:
            for t in tasks:
                d = os.path.join(a.results, run, "rows", arm)
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, t + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"task": t, "arm": arm, "passed": now[arm][t]["passed"], "total": now[arm][t]["total"],
                               "rows": now[arm][t]["rows"]}, f, indent=1)
                    f.write("\n")
        save_manifest(a.results, run, data)
    for t in tasks:
        pa, n, pb = now["A"][t]["passed"], now["A"][t]["total"], now["B"][t]["passed"]
        ratio = (pa / n) if n else 0.0
        rows.append(row("L8.kit.%s" % t, "Arm A (kit) passes at least 90 percent of the hidden checks of %s" % t,
                        "PASS" if n and ratio >= BAR else "FAIL", "A %d/%d (%.0f%%)" % (pa, n, 100 * ratio)))
        rows.append(row("L8.notworse.%s" % t, "Arm A is not worse than arm B (no kit) on %s" % t,
                        "PASS" if n and pa >= pb - MARGIN else "FAIL", "A %d/%d, B %d/%d" % (pa, n, pb, now["B"][t]["total"])))
    rules = sha_file(os.path.join(HERE, "RULES.md"))
    ok = rules == data.get("rules_sha256")
    rows.append(row("L8.integrity.rules", "The scoring rule is the one fixed before the run", "INFO" if ok else "FAIL",
                    "RULES.md %s, manifest %s" % (rules[:16], str(data.get("rules_sha256"))[:16]), 0 if ok else 1))
    missing = ["%s/%s" % (arm, t) for arm in ("A", "B") for t in tasks
               if not os.path.isdir(os.path.join(a.results, run, arm, t))]
    ok = not missing and len(tasks) == 15
    rows.append(row("L8.integrity.complete", "Both arms have stored output for all 15 tasks", "INFO" if ok else "FAIL",
                    "%d tasks, missing: %s" % (len(tasks), ", ".join(missing) or "none"), 0 if ok else 1))
    if getattr(a, "selftest", None) and os.path.isfile(a.selftest):
        with open(a.selftest, encoding="utf-8") as f:
            st = json.load(f)
    else:
        st = selftest(a.tasks, a.lib)
    bad = [r["task"] for r in st if not r["valid"]]
    ok = bool(st) and not bad
    rows.append(row("L8.integrity.checkers", "Every checker passes its self test", "INFO" if ok else "FAIL",
                    "%d of %d valid%s" % (len(st) - len(bad), len(st), "; invalid: " + ", ".join(bad) if bad else ""), 0 if ok else 1))
    rec = data.get("recorded") or {}
    rec_raw = data.get("recorded_raw") or {}
    diff = ["%s/%s now %d/%d, recorded %s" % (arm, t, now[arm][t]["passed"], now[arm][t]["total"], rec.get(arm, {}).get(t))
            for arm in ("A", "B") for t in tasks
            if rec.get(arm, {}).get(t) != [now[arm][t]["passed"], now[arm][t]["total"]]]
    diff += ["%s/%s original checker now %s, recorded %s" % (arm, t, raw[arm][t], rec_raw.get(arm, {}).get(t))
             for arm in ("A", "B") for t in tasks if rec_raw.get(arm, {}).get(t) != raw[arm][t]]
    ok = bool(rec) and bool(rec_raw) and not diff
    rows.append(row("L8.integrity.recompute", "Checking the stored output again gives the recorded numbers",
                    "INFO" if ok else "FAIL", "; ".join(diff[:6]) or "30 of 30 equal, with the corrected and with the original checkers",
                    0 if ok else 1))
    frozen = data.get("checkers")
    if frozen:
        changed = [t for t in tasks if frozen.get(t) != sha_file(os.path.join(a.tasks, t, "hidden", "check.py"))]
        rows.append(row("L8.integrity.frozen", "The checkers are the ones frozen when the run was opened, before any solver started",
                        "FAIL" if changed else "INFO", "changed since then: %s" % (", ".join(changed) or "none"), 1 if changed else 0))
    else:
        rows.append(row("L8.info.frozen", "Checker hashes were not stored when this run was opened", "INFO", "see bench/ERRATA.md"))
    files = (data.get("kit") or {}).get("files")
    if files:
        current = kit_files(ROOT)
        moved = sorted(k for k in set(files) | set(current) if files.get(k) != current.get(k))
        rows.append(row("L8.info.kit", "Kit files (bin, lib/eesx, kit, teams) that differ from the kit the solvers used", "INFO",
                        "%d: %s" % (len(moved), ", ".join(moved[:12]) or "none")))
    for name in sorted(os.listdir(a.results)):
        if name != run and os.path.isfile(manifest_path(a.results, name)):
            other = load_manifest(a.results, name)
            r1, a1, b1, n1 = recorded_rows(other.get("recorded") or {})
            r0, a0, b0, n0 = recorded_rows(other.get("recorded_raw") or other.get("recorded") or {})
            rows.append(row("L8.info.run.%s" % name, "Earlier run kept for the record (%s), not part of the score" % other.get("label", "?"), "INFO",
                            "recorded: %d rows, arm A %d/%d, arm B %d/%d; with the original checkers: %d rows, arm A %d/%d, arm B %d/%d"
                            % (r1, a1, n1, b1, n1, r0, a0, n0, b0, n0)))
    raw_rows = sum((raw["A"][t][1] > 0 and raw["A"][t][0] / raw["A"][t][1] >= BAR) + (raw["A"][t][1] > 0 and raw["A"][t][0] >= raw["B"][t][0] - MARGIN)
                   for t in tasks)
    ra, rb, rn = (sum(raw["A"][t][0] for t in tasks), sum(raw["B"][t][0] for t in tasks), sum(raw["A"][t][1] for t in tasks))
    rows.append(row("L8.info.raw", "The same stored output judged by the original checkers, as they were before the errata (bench/ERRATA.md)", "INFO",
                    "%d of %d rows; arm A %d/%d, arm B %d/%d hidden checks" % (raw_rows, 2 * len(tasks), ra, rn, rb, rn)))
    return finish(a, rows, data, now, tasks, raw)


def finish(a, rows, data, now, tasks, raw=None):
    scored = [r for r in rows if r["status"] in ("PASS", "FAIL") and ".integrity." not in r["id"]]
    passed = sum(r["status"] == "PASS" for r in scored)
    print("L8: %d of %d rows passed; integrity failures: %d" % (
        passed, len(scored), sum(r["status"] == "FAIL" and ".integrity." in r["id"] for r in rows)))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    if a.summary and data:
        lines = ["# Benchmark run %s (%s)" % (data["run"], data.get("label", "?")), "",
                 "- Kit: %s, tree %s" % (data["kit"]["version"], data["kit"]["tree_sha256"][:16]),
                 "- Solver: %s" % data.get("solver", "?"),
                 "- Rule: bench/RULES.md, sha256 %s" % str(data.get("rules_sha256"))[:16],
                 "- L8 rows passed: %d of %d" % (passed, len(scored)), "",
                 "| Task | Checker | Arm A (kit) | Arm B (no kit) | kit >= 90% | not worse | A, original checker | B, original checker |",
                 "|---|---|---|---|---|---|---|---|"]
        by = {r["id"]: r["status"] for r in rows}
        ta = tb = tn = 0
        for t in tasks:
            pa, n, pb = now["A"][t]["passed"], now["A"][t]["total"], now["B"][t]["passed"]
            # a checker that gave no result for one arm still counts with its full number of checks in the totals
            ta, tb, tn = ta + pa, tb + pb, tn + max(n, now["B"][t]["total"])
            ra = "%d/%d" % tuple(raw["A"][t]) if raw else "-"
            rb = "%d/%d" % tuple(raw["B"][t]) if raw else "-"
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t, "kit modules" if t in GROUP_KIT_CHECKER else "independent",
                "%d/%d" % (pa, n) if n else "no result", "%d/%d" % (pb, now["B"][t]["total"]) if now["B"][t]["total"] else "no result",
                by["L8.kit.%s" % t], by["L8.notworse.%s" % t], ra, rb))
        sa = sum(raw["A"][t][0] for t in tasks) if raw else 0
        sb = sum(raw["B"][t][0] for t in tasks) if raw else 0
        sn = sum(max(raw["A"][t][1], raw["B"][t][1]) for t in tasks) if raw else 0
        lines.append("| all 15 | | %d/%d (%.1f%%) | %d/%d (%.1f%%) | | | %d/%d (%.1f%%) | %d/%d (%.1f%%) |" % (
            ta, tn, 100.0 * ta / tn if tn else 0, tb, tn, 100.0 * tb / tn if tn else 0,
            sa, sn, 100.0 * sa / sn if sn else 0, sb, sn, 100.0 * sb / sn if sn else 0))
        for label, group in (("independent checkers", [t for t in tasks if t not in GROUP_KIT_CHECKER]),
                             ("checkers that reuse kit modules", [t for t in tasks if t in GROUP_KIT_CHECKER])):
            ga = sum(now["A"][t]["passed"] for t in group)
            gb = sum(now["B"][t]["passed"] for t in group)
            gn = sum(max(now["A"][t]["total"], now["B"][t]["total"]) for t in group)
            lines.append("| %s (%d tasks) | | %d/%d (%.1f%%) | %d/%d (%.1f%%) | | | | |" % (
                label, len(group), ga, gn, 100.0 * ga / gn if gn else 0, gb, gn, 100.0 * gb / gn if gn else 0))
        info = [r for r in rows if r["id"].startswith("L8.info.run.")]
        if info:
            lines += ["", "## Earlier runs (kept for the record, not part of the score)", ""]
            lines += ["- %s: %s" % (r["id"][len("L8.info.run."):], r["detail"]) for r in info]
        lines += ["", "One run per task and arm (n = 1). See bench/RULES.md for what this does and does not show,",
                  "and bench/ERRATA.md for the checker corrections made after the first run."]
        with open(a.summary, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench.py", description="EES team benchmark (layer L8)")
    ap.add_argument("--tasks", default=os.path.join(HERE, "tasks"))
    ap.add_argument("--results", default=os.path.join(HERE, "results"))
    ap.add_argument("--lib", default=os.environ.get("EES_LIB") or os.path.join(ROOT, "lib"))
    sub = ap.add_subparsers(dest="cmd")
    sp = sub.add_parser("selftest")
    sp.add_argument("--out")
    sp = sub.add_parser("open")
    sp.add_argument("--run", required=True)
    sp.add_argument("--label", default="FIRST", choices=("FIRST", "DEV"))
    sp.add_argument("--solver", required=True)
    sp = sub.add_parser("prepare")
    sp.add_argument("--arena", required=True)
    sp.add_argument("--arm", required=True, choices=("A", "B"))
    sp.add_argument("--public", required=True, help="folder with one sub-folder per task holding the public part")
    sp.add_argument("--kit", default=ROOT)
    sp = sub.add_parser("collect")
    sp.add_argument("--arena", required=True)
    sp.add_argument("--arm", required=True, choices=("A", "B"))
    sp.add_argument("--run", required=True)
    sp.add_argument("--max-bytes", type=int, default=3000000)
    sp = sub.add_parser("score")
    sp.add_argument("--run")
    sp.add_argument("--record", action="store_true")
    sp.add_argument("--selftest", help="result file of a selftest that just ran (bench.py selftest --out), to avoid running it twice")
    sp.add_argument("--out")
    sp.add_argument("--summary")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help(sys.stderr)
        return 2
    return {"selftest": cmd_selftest, "open": cmd_open, "prepare": cmd_prepare, "collect": cmd_collect, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
