# Benchmark run 2026-12-06-dev1 (DEV)

- Kit: 2.0.0-rc.1, tree f3d3abfe13889df2
- Solver: ClickUp Brain sub-agent, research mode, 120 steps for 3 tasks, same sandbox, no coding-agent harness; model name not exposed to the orchestrator
- Rule: bench/RULES.md, sha256 289cb489f8ef0c7e
- L8 rows passed: 27 of 30

| Task | Checker | Arm A (kit) | Arm B (no kit) | kit >= 90% | not worse | A, original checker | B, original checker |
|---|---|---|---|---|---|---|---|
| b1-cutlist | independent | 18/18 | 18/18 | PASS | PASS | 18/18 | 17/18 |
| b2-bomfix | independent | 15/18 | 15/18 | FAIL | PASS | 10/18 | 10/18 |
| c1-quote | independent | 23/23 | 23/23 | PASS | PASS | 23/23 | 23/23 |
| c2-deck | independent | 17/18 | 16/18 | PASS | PASS | 16/18 | 15/18 |
| d1-landing | kit modules | 21/21 | 19/21 | PASS | PASS | 21/21 | 18/21 |
| d2-diagram | kit modules | 16/16 | 15/16 | PASS | PASS | 16/16 | 15/16 |
| k1-plate | kit modules | no result | 2/19 | FAIL | FAIL | 0/0 | 1/19 |
| k2-dxfclean | kit modules | 19/20 | 20/20 | PASS | PASS | 17/20 | 19/20 |
| k3-gcode | kit modules | 18/18 | 17/18 | PASS | PASS | 16/18 | 17/18 |
| o1-handoff | independent | 21/21 | 20/21 | PASS | PASS | 8/21 | 8/21 |
| o2-logstatus | independent | 21/22 | 22/22 | PASS | PASS | 20/22 | 19/22 |
| r1-binfmt | independent | 18/20 | 19/20 | PASS | PASS | 18/20 | 19/20 |
| r2-reimpl | independent | 16/16 | 16/16 | PASS | PASS | 16/16 | 16/16 |
| s1-corpus | independent | 22/23 | 23/23 | PASS | PASS | 18/23 | 19/23 |
| s2-claims | independent | 24/24 | 24/24 | PASS | PASS | 22/24 | 22/24 |
| all 15 | | 269/297 (90.6%) | 269/297 (90.6%) | | | 239/297 (80.5%) | 238/297 (80.1%) |
| independent checkers (10 tasks) | | 195/203 (96.1%) | 196/203 (96.6%) | | | | |
| checkers that reuse kit modules (5 tasks) | | 74/94 (78.7%) | 73/94 (77.7%) | | | | |

## Earlier runs (kept for the record, not part of the score)

- 2026-12-06-first: recorded: 29 rows, arm A 293/297, arm B 289/297; with the original checkers: 23 rows, arm A 259/297, arm B 261/297

One run per task and arm (n = 1). See bench/RULES.md for what this does and does not show,
and bench/ERRATA.md for the checker corrections made after the first run.
