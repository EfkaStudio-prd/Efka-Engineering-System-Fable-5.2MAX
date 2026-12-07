# bomkit

Fix the four reported BOM symptoms while preserving the public API. `Part(code, name="", unit_cost=Decimal("0"))` describes a component. `BomLine(parent, child, quantity, unit="mm")` describes one edge; loader quantities are converted to millimetres for `mm`, `cm`, and `m`.

`load_bom(path)` reads CSV columns `parent,child,quantity,unit`. `parse_number` accepts ordinary dot decimals, decimal-comma values such as `1,5`, and values with dot thousands separators plus a decimal comma such as `1.250,5`. `to_mm` converts a value and unit to a Decimal number of millimetres.

`roll_up(root, lines, quantity=Decimal("1"))` returns a dictionary of leaf code to quantity. Quantities multiply along every path, including when a sub-assembly is used by several parents. A cycle raises `BomCycleError`, whose message names the complete cycle path.

`line_cost(line, parts, waste_factor=Decimal("0"))` computes one line cost. `total_cost(root, lines, parts, waste_factor=Decimal("0"))` expands a BOM and sums its component costs. Waste factor 0.10 means 10 percent. Every line and total uses Decimal round-half-up to two decimals; do not use binary floating-point currency rounding. `money_round` exposes that rounding. `format_rp(value)` returns Indonesian Rupiah such as `Rp 1.250.000,50`.

Deliver fixed code in `bomkit/`, at least four new regression test functions in `tests/`, and `FIX_NOTES.md` with one section per symptom naming the root-cause function. Keep the existing function names and signatures exactly unchanged. This is a minimal fix: change at most 80 lines inside `bomkit/`, add no third-party imports, and keep the original tests passing.
