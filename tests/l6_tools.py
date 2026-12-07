"""L6 and L7: run the unittest files in tests/tools and report one row per test.

L6 = every checker and tool module of lib/eesx. L7 = the harness adapters (test_harness.py).
A skipped test (an optional program such as LibreOffice is missing) becomes an INFO row, not a PASS.
"""
import io
import os
import sys
import unittest

from common import RES, ROOT, check

TOOLS = os.path.join(ROOT, "tests", "tools")


class _Rows(unittest.TestResult):
    def __init__(self, layer):
        super().__init__()
        self.layer = layer
        self.count = 0

    def _id(self, test):
        parts = test.id().split(".")
        return "%s.%s.%s" % (self.layer, parts[0].replace("test_", ""), parts[-1].replace("test_", ""))

    def _name(self, test):
        return "%s: %s" % (test.id().split(".")[0], test.id().split(".")[-1].replace("_", " "))

    def addSuccess(self, test):
        self.count += 1
        check(self._id(test), self._name(test), True)

    def addFailure(self, test, err):
        self.count += 1
        check(self._id(test), self._name(test), False, self._exc_info_to_string(err, test)[-600:])

    addError = addFailure

    def addSkip(self, test, reason):
        RES.append({"id": self._id(test), "layer": self.layer, "name": self._name(test), "status": "INFO",
                    "critical": False, "detail": "skipped: %s" % reason})


def _run(layer, pattern, minimum):
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    suite = unittest.defaultTestLoader.discover(TOOLS, pattern=pattern, top_level_dir=TOOLS)
    res = _Rows(layer)
    keep_out, keep_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
    try:
        suite.run(res)
    finally:
        sys.stdout, sys.stderr = keep_out, keep_err
    check("%s.suite.%s" % (layer, pattern[5:-3]), "%s %s: tes unit ditemukan dan selesai (%d tes)" % (layer, pattern, res.count), res.count >= minimum,
          "hanya %d tes yang jalan, minimum %d" % (res.count, minimum), True)


def l6():
    for name in sorted(f for f in os.listdir(TOOLS) if f.startswith("test_") and f.endswith(".py") and f != "test_harness.py"):
        _run("L6", name, 5)


def l7():
    _run("L7", "test_harness.py", 15)
