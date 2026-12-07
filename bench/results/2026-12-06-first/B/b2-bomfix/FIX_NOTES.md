# Fix notes

## Shared and deep roll-up quantities

The root cause was the `roll_up` function in `bomkit/rollup.py`: one global `seen` set discarded later uses of a shared assembly. Expansion now tracks only the active recursion path, so every branch and depth-three path contributes its multiplied quantity.

## Locale-aware quantities

The root cause was `parse_number` in `bomkit/loader.py`, which removed commas instead of treating a comma as the decimal separator. It now accepts ordinary dot decimals, decimal-comma values, and dot-grouped European values before `to_mm` applies the existing mm/cm/m conversion.

## Financial currency rounding

The root cause was `money_round` in `bomkit/cost.py`, which converted to a binary float and used Python's binary-oriented rounding. It now quantizes `Decimal` values with `ROUND_HALF_UP`, and line and total calculations continue to round through that function.

## Cyclic assemblies

The cycle root cause was `roll_up` failing to detect an ancestor on the current path. It now raises `BomCycleError`; the `BomCycleError` class reports the complete repeated path in both `path` and its message.
