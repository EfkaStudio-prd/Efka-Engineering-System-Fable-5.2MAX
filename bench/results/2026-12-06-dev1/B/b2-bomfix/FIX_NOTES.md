# Fix notes

## Shared and deep BOM quantities

The root cause was in `roll_up`: its `seen` set suppressed later uses of a
shared assembly and prevented multiplication through deeper branches. The
function now tracks only the active recursion stack and accumulates every path.

## Cycle reporting

The root cause was also in `roll_up`, which had no active-path cycle error and
could recurse until `RecursionError`. It now raises `BomCycleError` with the
complete cycle path (including the repeated starting code).

## European number parsing

The root cause was `parse_number` in `loader.py`, which removed commas instead
of treating a comma as the decimal separator. It now handles decimal commas and
dot thousands separators while retaining ordinary dot decimals.

## Currency rounding and formatting

The root cause was `money_round` in `cost.py`, which converted through a binary
float and used Python's non-financial rounding. It now uses `Decimal.quantize`
with `ROUND_HALF_UP`; `format_rp` consequently formats the correctly rounded
amount in Indonesian Rupiah notation.
