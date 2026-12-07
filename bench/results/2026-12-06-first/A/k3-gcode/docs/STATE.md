# STATE
Last updated: 2025-02-14 by CAD solver

| Item | Gate and status | Last change | Open questions | Evidence |
|---|---|---|---|---|
| G-code repair | G0-G5, PASS | Repaired eight seeded defects and independently simulated geometry | Controller dialect was not supplied; physical/CAM test not run | job_fixed.check.txt; simulate_fixed.txt |

## Now
- Active task: complete.
- Next three actions: none for this project.

## Locked versions
| Tool | Pin | Since | Why |
|---|---|---|---|
| EES G-code checker | installed kit | 2025-02-14 | Required safety validation |

## Do not touch
- `input/job.nc` is source evidence and remains unchanged.

## Traps
- Original line 12 relied on a modal feed; the repaired program writes a positive feed on every cutting motion explicitly.
