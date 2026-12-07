# Cutlist planner

`cutlist.py` plans rectangular CNC parts on one or more rectangular sheets using a deterministic first-fit-decreasing shelf packer. Parts are sorted by decreasing area and may be rotated unless rotation is disabled or the row has `grain=1`.

## Usage

```sh
python3 cutlist.py --parts parts.csv --sheet 2440x1220 --kerf 3 --out plan.json [--no-rotate]
```

### Flags

- `--parts PATH` — required UTF-8 CSV input. Required columns are `name,length,width,qty`; optional `grain` defaults to `0`. Each quantity is a positive integer.
- `--sheet LxW` — required positive sheet length and width, separated by a lowercase `x` (for example, `2440x1220`).
- `--kerf K` — required non-negative numeric gap between adjacent parts and shelves.
- `--out PATH` — required path for the JSON plan. It is written only after validation succeeds.
- `--no-rotate` — optional flag that forbids rotation for every part. Grain-1 parts are never rotated even without this flag.
- `--help` — show command-line help.

Coordinates are lower-left corners. In the JSON output, `length` runs along X and `width` runs along Y. Sheet indexes start at 1. `summary.used_area` is the total area of all part instances, and `summary.waste_pct` is the percentage of unused sheet area, rounded to two decimals.

Invalid CSV data, dimensions, quantities, sheet syntax, kerf, or parts that cannot fit in an allowed orientation produces an error on stderr and exit status 2 without writing the output file.
