# STATE
Last updated: 2025-04-01 by solver

| Item | Gate and status | Last change | Open questions | Evidence |
|---|---|---|---|---|
| r1-binfmt EFK decoder | R8, PASS WITH ENVIRONMENT NOTE | Implemented clean-room decoder and format notes | None for supplied format corpus | docs/evidence/r1-binfmt/ |

## Now
- Active task: none.
- Deliverables: `decode.py`, `FORMAT.md`.

## Locked versions
| Tool | Pin | Since | Why |
|---|---|---|---|
| Python | 3.12 runtime | 2025-04-01 | Standard-library implementation. |

## Do not touch
- `input/` samples are evidence originals; decoder reads but does not modify them.

## Traps
- Tool and path section starts are directory-driven and 4-byte aligned; do not use sample-specific offsets.
