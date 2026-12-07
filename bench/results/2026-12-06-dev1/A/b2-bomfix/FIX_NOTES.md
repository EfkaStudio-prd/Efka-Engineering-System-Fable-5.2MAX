# Fix notes

## Shared and deep BOM paths
The root cause was in `roll_up`: a global `seen` set discarded later uses of a shared assembly. Expansion now multiplies every edge on every path and tracks only the active recursion path.

## Locale-aware quantities
The root cause was in `parse_number`: commas were removed as if they were grouping separators. Comma decimals and dot-grouped European values are now parsed before unit conversion in `to_mm` and CSV loading.

## Financial rounding
The root cause was in `money_round`: it converted values through binary `float` and used Python's binary rounding. It now converts through `Decimal` and quantizes with round-half-up to cents.

## Cyclic assemblies
The root cause was the cycle handling in `roll_up` (reported as `BomCycleError`). It now raises `BomCycleError` with a complete repeated-node path instead of silently returning or reaching `RecursionError`.
