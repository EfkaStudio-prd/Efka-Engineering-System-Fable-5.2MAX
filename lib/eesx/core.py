"""Shared result model for the `ees check` tools. Python 3.8+, stdlib only.

A checker builds a Report, adds rows and facts, and returns it. The CLI prints it and exits with
exit_code(): 0 when there is no FAIL row, 1 otherwise.

Status words
  PASS  the rule is met
  FAIL  must be fixed before the file is used
  WARN  read it, then fix it or explain it in the report
  INFO  an observation, never counted
"""
import json

STATUSES = ("PASS", "FAIL", "WARN", "INFO")
_ORDER = {"FAIL": 0, "WARN": 1, "PASS": 2, "INFO": 3}


def num(x, nd=3):
    """Format a number for messages: fixed decimals, no exponent, no negative zero."""
    try:
        s = "%.*f" % (nd, float(x))
    except (TypeError, ValueError):
        return str(x)
    if float(s) == 0:
        s = s.lstrip("-")
    return s


class Report(object):
    """Rows of one check run. Row id is '<kind>.<check id>', for example 'gcode.units'."""

    def __init__(self, kind, target):
        self.kind = str(kind)
        self.target = str(target)
        self.rows = []
        self.facts = {}

    def add(self, status, cid, msg, detail=""):
        if status not in STATUSES:
            raise ValueError("unknown status %r" % (status,))
        self.rows.append({"id": "%s.%s" % (self.kind, cid), "status": status, "msg": str(msg),
                          "detail": str(detail)[:600]})
        return status == "PASS"

    def ok(self, cid, msg, cond, detail=""):
        """PASS when cond is true, else FAIL."""
        return self.add("PASS" if cond else "FAIL", cid, msg, "" if cond else detail)

    def soft(self, cid, msg, cond, detail=""):
        """PASS when cond is true, else WARN."""
        return self.add("PASS" if cond else "WARN", cid, msg, "" if cond else detail)

    def fail(self, cid, msg, detail=""):
        return self.add("FAIL", cid, msg, detail)

    def warn(self, cid, msg, detail=""):
        return self.add("WARN", cid, msg, detail)

    def info(self, cid, msg, detail=""):
        return self.add("INFO", cid, msg, detail)

    def fact(self, key, value):
        self.facts[str(key)] = value

    def count(self, status):
        return sum(1 for r in self.rows if r["status"] == status)

    def ids(self, status):
        return [r["id"] for r in self.rows if r["status"] == status]

    def verdict(self):
        return "FAIL" if self.count("FAIL") else "PASS"

    def exit_code(self):
        return 1 if self.count("FAIL") else 0

    def to_dict(self):
        return {"kind": self.kind, "target": self.target, "verdict": self.verdict(),
                "counts": dict((s, self.count(s)) for s in STATUSES), "rows": self.rows, "facts": self.facts}

    def to_json(self):
        return json.dumps(self.to_dict(), indent=1, sort_keys=True, default=str)

    def render(self):
        out = ["EES check %s: %s" % (self.kind, self.target)]
        width = max([len(r["id"]) for r in self.rows] or [8])
        for r in sorted(self.rows, key=lambda r: _ORDER[r["status"]]):
            out.append("%-4s  %-*s  %s" % (r["status"], width, r["id"], r["msg"]))
            if r["detail"]:
                out.append("      %s" % r["detail"].replace("\n", " "))
        if self.facts:
            out.append("FACTS")
            for k in sorted(self.facts):
                out.append("  %s: %s" % (k, self.facts[k]))
        n = self.count("PASS") + self.count("FAIL") + self.count("WARN")
        out.append("RESULT: %s (%d checks: %d PASS, %d FAIL, %d WARN, %d INFO)" % (
            self.verdict(), n, self.count("PASS"), self.count("FAIL"), self.count("WARN"), self.count("INFO")))
        return "\n".join(out)
