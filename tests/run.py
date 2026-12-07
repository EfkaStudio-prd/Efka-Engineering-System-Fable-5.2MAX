#!/usr/bin/env python3
"""EES Fable MAX tests. L1: guard hooks. L2: ees CLI and installer, offline with stub tools.
L6: unit tests of the team tools (lib/eesx). L7: unit tests of the harness adapters. Stdlib only.

Usage: python3 tests/run.py [--out results.json] [--only L1|L2|L6|L7]
Exit code 1 when any check fails. Nothing here needs the network, sudo or a real Claude Code.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from common import RES, TMP, check  # noqa: E402
import l1_guard  # noqa: E402
import l1_harness  # noqa: E402
import l2_cli  # noqa: E402
import l2_extra  # noqa: E402
import l2_harness  # noqa: E402
import l6_tools  # noqa: E402


def main():
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""
    for name, fn in (("L1", l1_guard.l1), ("L1", l1_harness.l1), ("L2", l2_cli.l2), ("L2", l2_extra.l2x), ("L2", l2_harness.l2h),
                     ("L6", l6_tools.l6), ("L7", l6_tools.l7)):
        if only and only != name:
            continue
        try:
            fn()
        except Exception as e:
            import traceback
            check(name + ".crash", "Suite %s selesai tanpa crash" % name, False, traceback.format_exc()[-600:], True)
    shutil.rmtree(TMP, ignore_errors=True)
    fails = [r for r in RES if r["status"] == "FAIL"]
    for r in RES:
        print("%s  %-26s %s%s" % (r["status"], r["id"], r["name"], ("\n      " + r["detail"]) if r["detail"] else ""))
    print("\n%d checks, %d failed" % (len(RES), len(fails)))
    if out:
        json.dump({"suite": "unit", "checks": RES}, open(out, "w"), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
