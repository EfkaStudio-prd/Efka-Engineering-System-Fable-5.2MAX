#!/usr/bin/env python3
"""EES Fable MAX scorecard (stdlib only). Collects every check result under an evidence folder and writes
SCORECARD.md and scorecard.json.

Usage: python3 tools/scorecard.py --evidence DIR --out DIR [--sha SHA]

Score = sum over layers of weight * PASS / (PASS + FAIL). INFO rows are observations and do not count.
Verdict READY needs a score of at least 98, no critical FAIL, and every layer reporting a minimum number of checks,
so a crashed job cannot hide as "nothing failed".
"""
import json
import os
import re
import sys
import time

LAYERS = [
    ("L0", "Lint statis: JSON, shell, Python, frontmatter skill, rujukan silang, pin versi, tim, aturan benchmark", 5, 40),
    ("L1", "Guard hook: fixture perintah dan file, payload lima harness, fail closed, memori sesi", 10, 40),
    ("L2", "CLI ees dan installer, offline dengan tool tiruan", 10, 45),
    ("L3", "Instalasi nyata di mesin bersih (runner Ubuntu dan container)", 15, 20),
    ("L4", "Add-on dan MCP: REA, browser, .NET, Kaitai, Android, Ghidra, gh", 5, 8),
    ("L5", "Claude Code CLI asli + model tiruan: hook, izin, sandbox, skill, subagent, memori", 20, 90),
    ("L6", "Alat tim (ees check, pack, binview, cad): tes unit tiap pemeriksa di dua versi Ubuntu", 10, 300),
    ("L7", "Adapter harness (Codex, Gemini, Cursor, Copilot, OpenCode): file yang dibuat, perintah hook, fail closed, bolak-balik add/remove", 10, 30),
    ("L8", "Benchmark tim dengan model asli: 15 tugas, lengan kit dan tanpa kit, checker tersembunyi dihitung ulang di CI", 15, 30),
]
ADOPTION = [
    ("A1", "install.sh dijalankan di WSL2 laptop kamu, lalu `ees doctor` SIAP"),
    ("A2", "Sesi Claude Code dengan model asli di proyek `ees new` (login, /ees-start)"),
    ("A3", "Pilot build: satu app kecil lewat G0 sampai G7"),
    ("A4", "Pilot reverse engineering: satu kasus lewat R0 sampai R5"),
    ("A5", "Pilot craft: satu kasus lewat C0 sampai C5"),
    ("A6", "Review model kedua dijalankan sekali dan direkonsiliasi"),
    ("A7", "Satu sesi nyata per harness lain (Codex, Gemini CLI, Cursor, Copilot CLI, OpenCode): skill terbaca dan guard memblokir `sudo true`"),
    ("A8", "Benchmark tim diulang dengan model gratis atau open source (butuh endpoint dan kunci dari kamu)"),
    ("A9", "Satu DXF dan satu G-code yang lolos `ees check` dibuka di Aspire dan dijalankan kering di TPM 1325 oleh kamu"),
    ("A10", "Jalur Brain ke agent di laptop (antrean GitHub privat + worker WSL) dijalankan sekali ujung ke ujung"),
]


def load(top):
    rows = []
    for base, _, files in os.walk(top):
        for f in sorted(files):
            p = os.path.join(base, f)
            src = os.path.relpath(p, top)
            try:
                got = []
                if re.match(r"^l\d+\.jsonl$", f):
                    got = [json.loads(line) for line in open(p, encoding="utf-8", errors="replace") if line.strip()]
                elif f in ("l0.json", "l12.json", "results.json"):
                    got = json.load(open(p, encoding="utf-8", errors="replace"))["checks"]
                for r in got:
                    if not (isinstance(r, dict) and r.get("id") and r.get("status") in ("PASS", "FAIL", "INFO")):
                        raise ValueError("baris hasil tidak lengkap: %r" % (r,))
                    r["src"] = src
                    rows.append(r)
            except Exception as e:
                rows.append({"id": "L9.unreadable", "layer": "L9", "name": "Berkas hasil tidak terbaca: %s" % src, "status": "FAIL", "critical": True,
                             "detail": str(e), "src": src})
    return rows


def main():
    arg = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    top, out = arg["--evidence"], arg["--out"]
    os.makedirs(out, exist_ok=True)
    rows = load(top)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    version = open(os.path.join(root, "VERSION")).read().strip()
    score, table, fails, infos = 0.0, [], [], []
    for lid, title, weight, minimum in LAYERS:
        rs = [r for r in rows if r.get("layer") == lid]
        p = sum(r["status"] == "PASS" for r in rs)
        f = sum(r["status"] == "FAIL" for r in rs)
        i = sum(r["status"] == "INFO" for r in rs)
        if p + f < minimum:
            rs.append({"id": lid + ".underreported", "layer": lid, "name": "Lapis %s melaporkan %d cek, minimum %d (job gagal jalan?)" % (lid, p + f, minimum),
                       "status": "FAIL", "critical": True, "detail": "", "src": "-"})
            f += 1
        rate = (p / float(p + f)) if (p + f) else 0.0
        score += weight * rate
        table.append((lid, title, weight, p, f, i, rate))
        fails += [r for r in rs if r["status"] == "FAIL"]
        infos += [r for r in rs if r["status"] == "INFO"]
    fails += [r for r in rows if r.get("layer") not in [x[0] for x in LAYERS] and r["status"] == "FAIL"]
    crit = [r for r in fails if r.get("critical")]
    ready = score >= 98.0 and not crit
    md = ["# Scorecard EES Fable MAX %s" % version, "",
          "Commit `%s`, dihitung %s UTC dari bukti CI di folder ini." % (arg.get("--sha", "?")[:12], time.strftime("%Y-%m-%d %H:%M", time.gmtime())), "",
          "## Skor kit: %.1f dari 100, %s" % (score, "SIAP" if ready else "BELUM SIAP"), "",
          "Arti skor: bagian cek otomatis yang lulus di mesin CI bersih, dibobot per lapis. L0 sampai L7 mengukur kit (installer, "
          "guardrail, skill, alat tim, adapter harness). L8 adalah satu benchmark kecil dengan satu model asli (15 tugas, sekali jalan "
          "per lengan): petunjuk, bukan bukti statistik. Skor ini bukan bukti di laptop kamu, bukan bukti untuk model lain, dan bukan "
          "bukti sesi nyata di harness selain Claude Code (lihat gate adopsi). Syarat SIAP: skor minimal 98, nol FAIL kritis, semua "
          "lapis melapor.", "",
          "| Lapis | Yang diuji | Bobot | PASS | FAIL | INFO | Nilai |", "|---|---|---|---|---|---|---|"]
    for lid, title, weight, p, f, i, rate in table:
        md.append("| %s | %s | %d | %d | %d | %d | %.1f |" % (lid, title, weight, p, f, i, weight * rate))
    md += ["", "FAIL kritis: %d. FAIL lain: %d." % (len(crit), len(fails) - len(crit)), ""]
    if fails:
        md.append("## FAIL")
        for r in fails:
            md.append("- %s`%s` %s (%s) :: %s" % ("KRITIS " if r.get("critical") else "", r["id"], r["name"], r.get("src", ""), str(r.get("detail", ""))[:400].replace("\n", " ")))
        md.append("")
    md += ["## Gate adopsi (di luar skor, hanya bisa dijalankan di mesin kamu)", "", "| ID | Gate | Status |", "|---|---|---|"]
    md += ["| %s | %s | NOT_RUN |" % a for a in ADOPTION]
    md += ["", "## Pengamatan (INFO, tidak dihitung)", ""]
    for r in infos[:60]:
        md.append("- `%s` %s :: %s" % (r["id"], r["name"], str(r.get("detail", ""))[:260].replace("\n", " ")))
    open(os.path.join(out, "SCORECARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"version": version, "sha": arg.get("--sha", ""), "score": round(score, 2), "ready": ready, "critical_fails": len(crit), "fails": len(fails),
               "layers": [{"id": t[0], "weight": t[2], "pass": t[3], "fail": t[4], "info": t[5], "points": round(t[2] * t[6], 2)} for t in table],
               "fail_ids": [r["id"] for r in fails], "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              open(os.path.join(out, "scorecard.json"), "w"), indent=1)
    print("\n".join(md[:24]))
    sys.exit(0)


if __name__ == "__main__":
    main()
