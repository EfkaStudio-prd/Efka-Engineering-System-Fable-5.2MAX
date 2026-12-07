# Cutlist planner

`cutlist.py` plans rectangular CNC parts on one or more sheets using a deterministic first-fit-decreasing shelf packer. It is intended for metric dimensions in the same unit as the sheet and kerf values (normally millimetres).

## Usage

```sh
python3 cutlist.py --parts parts.csv --sheet 2440x1220 --kerf 3 --out plan.json
```

### Flags

- `--parts PATH` (required): CSV input. The header must include `name`, `length`, `width`, and `qty`; the optional `grain` column defaults to `0` when omitted. `qty` expands a row into repeated instances. Grain `1` parts cannot rotate.
- `--sheet LxW` (required): positive sheet length and width, separated by `x`. The output uses length along X and width along Y.
- `--kerf K` (required): non-negative separation between neighbouring placements, in the same units as the dimensions.
- `--out PATH` (required): JSON output path. The file is written only after all input has been validated and packing succeeds.
- `--no-rotate`: disable rotation for all parts, including parts whose grain is `0`.
- `--help`: show the command-line help.

The CSV `grain` column is optional; omitted grain values default to `0`. Dimensions and quantities must be numeric, dimensions must be positive, and quantities must be positive integers. An invalid CSV, empty CSV, malformed sheet, negative kerf, or part that fits in neither permitted orientation exits with status `2` and reports the error on standard error.

## Output

The JSON contains the sheet dimensions, kerf, one-based sheet records, and a summary. Placement `x` and `y` coordinates are lower-left corners. `length` runs along X and `width` along Y. `rotated` is true only when the part's CSV length and width have been exchanged. `used_area` is the sum of all part areas; `waste_pct` is the sheet-area waste rounded to two decimal places.

```json
{
  "sheet": {"length": 2440, "width": 1220},
  "kerf": 3,
  "sheets": [{"index": 1, "placements": []}],
  "summary": {"sheets": 1, "parts": 0, "used_area": 0, "waste_pct": 0}
}
```
