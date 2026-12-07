# Fix notes

## Shared and deep roll-up
Root cause: `roll_up` in `bomkit/rollup.py` used a global `seen` set, dropping valid repeated paths. It now tracks only the active path and multiplies every edge.

## Locale number parsing
Root cause: `parse_number` in `bomkit/loader.py` removed commas instead of recognising decimal commas and grouped separators.

## Financial rounding
Root cause: `money_round` in `bomkit/cost.py` converted Decimal values to binary floats and used tie-to-even rounding. It now quantizes with `ROUND_HALF_UP`.

## Cyclic BOM
Root cause: the recursive visitor inside `roll_up` in `bomkit/rollup.py` had no active-path check, so cycles reached RecursionError. It now raises `BomCycleError` with the cycle path.
