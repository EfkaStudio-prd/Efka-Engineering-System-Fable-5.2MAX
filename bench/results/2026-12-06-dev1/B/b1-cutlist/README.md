# Cutlist planner

`cutlist.py` packs rectangular CNC parts onto sheets with a deterministic
first-fit-decreasing shelf algorithm. Coordinates in the JSON output are
lower-left corners; `length` runs along X and `width` along Y.

## Usage

```text
python3 cutlist.py --parts parts.csv --sheet 2440x1220 --kerf 3 --out plan.json [--no-rotate]
```

### Flags

- `--parts PATH` (required): CSV input. It must contain `name,length,width,qty`;
  the optional `grain` column defaults to `0`. Quantity is expanded into
  individual placements. A grain value of `1` forbids rotation.
- `--sheet LxW` (required): positive sheet length and width. `L` is the X
  dimension and `W` is the Y dimension.
- `--kerf K` (required): non-negative cut separation in the same units as the
  dimensions. Adjacent placements include at least this gap.
- `--out PATH` (required): destination JSON file.
- `--no-rotate`: forbid rotation for all parts, in addition to the grain rule.
- `-h, --help`: show command-line help.

Invalid CSV values, empty input, impossible parts, or malformed dimensions are
reported on stderr with exit status 2 and do not create an output file.
