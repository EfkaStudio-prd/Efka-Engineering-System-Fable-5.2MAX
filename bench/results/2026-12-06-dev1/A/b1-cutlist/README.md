# Cutlist planner

`cutlist.py` plans rectangular CSV parts on one or more CNC sheets using a deterministic first-fit-decreasing shelf packer. Parts may be rotated unless rotation is disabled or the row has `grain=1`.

## Usage

```sh
python3 cutlist.py --parts parts.csv --sheet 2440x1220 --kerf 3 --out plan.json
```

### Flags

- `--parts PATH` (required): CSV input. Required columns are `name,length,width,qty`; optional `grain` defaults to `0`. Quantity is an integer of at least one, dimensions are positive numbers, and grain is `0` or `1`.
- `--sheet LxW` (required): positive sheet length and width, separated by a lower-case or upper-case `x`.
- `--kerf NUMBER` (required): non-negative separation between neighboring parts.
- `--out PATH` (required): JSON output path. The file is written only after all inputs validate and every part can be placed.
- `--no-rotate`: prohibit rotation for all parts. Grain-1 parts are never rotated even without this flag.
- `-h`, `--help`: show command help and exit.

The JSON reports lower-left placement coordinates. `length` runs along X and `width` along Y; `used_area` is the sum of part areas and `waste_pct` is the sheet-area waste rounded to two decimals. Invalid input prints an error to stderr and exits with status 2.
