# BOMKit bug fix

## Goal
Fix the four user-reported defects in the supplied small Python package `bomkit/`. The package is intentionally seeded with bugs; the README describes its intended behavior and `ISSUE.md` gives symptoms without code locations.

## Inputs
The package has four modules: `model.py` defines `Part` and `BomLine` dataclasses; `loader.py` loads BOM CSV lines and supports mm, cm, and m; `rollup.py` expands multi-level bills of materials; and `cost.py` calculates currency. Existing tests in `tests/` are a shallow baseline. A BOM line has parent, child, quantity, and unit. Public functions and their current signatures are documented in README and must remain usable.

## Deliverables
Fix the code in `bomkit/` in place. Add at least four new regression test functions under `tests/`; they must pass with `python3 -m unittest discover -s tests`. Add `FIX_NOTES.md` with one section for each reported symptom, naming the function containing its root cause.

## Requirements
1. Roll-up quantities multiply down every path, including depth-three paths. If a sub-assembly is used by several parents or branches, every use is counted. A cycle raises `BomCycleError`, not `RecursionError`, and its message and `path` identify the complete cycle.
2. `parse_number` reads ordinary numbers, decimal-comma values such as `1,5`, and grouped values such as `1.250,5`. `to_mm` and CSV loading continue to convert mm, cm, and m to millimetres.
3. Currency uses `Decimal` and round-half-up to two decimal places, including `2.675 -> 2.68`, for each line and totals. `format_rp` produces Indonesian Rupiah such as `Rp 1.250.000,50`.
4. The original tests continue to pass, and all your regression tests pass. Public API names and signatures remain unchanged.
5. The checker runs additional hidden API tests for shared assemblies, locale parsing, units, half-up edge values, cycle paths, totals, and formatting; all must pass.
6. The checker verifies that no third-party import was added, that the package diff is no more than 80 changed lines against its pristine original, and that `FIX_NOTES.md` names `roll_up`, `parse_number`, `money_round`, and `BomCycleError`.

## Limits
Use Python 3.12 standard-library modules only, work only inside this folder, and do not install packages or use the network. Make a minimal fix; tests do not count toward the 80 changed-line limit.
