# STATE
Last updated: 2025-04-01 by solver

| Item | Gate and status | Last change | Open questions | Evidence |
|---|---|---|---|---|
| r2-reimpl workshop label utility | R8, PASS | Clean-room reimplementation and exact differential verification completed | None for supplied executable | docs/evidence/r2-reimpl/ |

## Now
- Active task: none.
- Deliverables: `reimpl.py`, `NOTES.md`.

## Locked versions
| Tool | Pin | Since | Why |
|---|---|---|---|
| Python | 3.12 runtime | 2025-04-01 | Standard-library implementation. |

## Do not touch
- `input/legacy_tool` is an evidence original; never modify or load it from the implementation.

## Traps
- Validation checks length before first-character and interior-character checks; preserve this error precedence.
