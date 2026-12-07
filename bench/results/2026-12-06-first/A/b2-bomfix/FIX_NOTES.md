# BOMKit fix notes

## Shared assemblies and deep roll-up

The root cause was `roll_up`: a global `seen` set skipped a component after the first branch visited it. The traversal now tracks only the active ancestor path, so every branch and every depth multiplies its edge quantities, while still detecting a cycle.

## European quantity parsing

The root cause was `parse_number`, which removed commas as if they were grouping separators. It now treats a comma as the decimal separator and removes dot grouping separators when the European `1.250,5` form is present. `to_mm` and CSV loading retain their mm, cm, and m conversion behavior.

## Currency half-up rounding

The root cause was `money_round`, which converted through binary `float` and Python's tie-to-even rounding. It now quantizes `Decimal` values to cents with `ROUND_HALF_UP`, so line and total calculations handle values such as `2.675` correctly.

## Cycle reporting

The domain error is `BomCycleError`. `roll_up` raises it when the active ancestor path repeats, and the error's `path` plus message contain the complete cycle, such as `A -> B -> C -> A`, instead of allowing a `RecursionError`.
