# Cutlist planner

## Goal
Write `cutlist.py`, a deterministic command-line sheet cutting planner for a CNC workshop. A simple first-fit-decreasing shelf packer with rotation is sufficient for the supplied tests; no optimal nesting is required.

## Inputs
Run `python3 cutlist.py --parts parts.csv --sheet 2440x1220 --kerf 3 --out plan.json [--no-rotate]`. The CSV has columns `name,length,width,qty,grain`; `grain` may be omitted and defaults to 0. Grain 1 parts must not rotate. Dimensions, quantity, and kerf are numeric; quantity must be at least 1. `--sheet` is positive `LxW`, and the kerf is non-negative.

## Deliverables
Create `cutlist.py` and `README.md`. The README documents every flag. The output JSON is `{"sheet":{"length":L,"width":W},"kerf":K,"sheets":[{"index":1,"placements":[{"name":...,"x":...,"y":...,"length":...,"width":...,"rotated":true|false}]}],"summary":{"sheets":n,"parts":n,"used_area":a,"waste_pct":p}}`. Coordinates are lower-left corners; placed `length` runs along X and `width` along Y. `rotated` is true exactly when placed length equals the CSV width.

## Requirements
1. Place every CSV part instance exactly once, inside a sheet, with no overlap: two placements on one sheet must be separated by at least the kerf in X or Y. Rotation is forbidden by `--no-rotate` and by grain 1.
2. Make the rotation flag and all dimensions truthful. Preserve names, including repeated instances.
3. Make the summary truthful: `used_area` is the sum of all part areas; `waste_pct = 100 * (1 - used_area / (sheets * sheet length * sheet width))`, rounded to 2 decimals.
4. Two runs with identical inputs produce byte-identical JSON. Use one-based sheet indexes.
5. Invalid input (missing column, non-numeric value, quantity below 1, an instance that fits in neither allowed orientation, empty CSV, or malformed `--sheet`) exits 2, writes a message to stderr, and does not create the output file.
6. Use no more than `max(LB + 1, ceil(1.5 * LB))` sheets, where `LB = ceil(total part area / sheet area)`. The checker supplies cases for which a first-fit-decreasing shelf packer meets this limit.

## Limits
Use only Python 3.12 standard-library facilities, work only in this folder, and do not install packages or use the network. `--help` must work.
