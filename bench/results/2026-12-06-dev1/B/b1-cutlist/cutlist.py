#!/usr/bin/env python3
"""Deterministic first-fit-decreasing shelf planner for rectangular sheet parts."""
import argparse
import csv
import json
import math
import os
import sys
from dataclasses import dataclass


class InputError(Exception):
    pass


@dataclass(frozen=True)
class Part:
    name: str
    length: float | int
    width: float | int
    grain: int
    ordinal: int


@dataclass
class Shelf:
    y: float
    height: float
    next_x: float


@dataclass
class Sheet:
    shelves: list
    next_y: float
    placements: list


def number(text, label):
    raw = "" if text is None else str(text).strip()
    if not raw:
        raise InputError(f"{label} must be numeric")
    try:
        value = float(raw)
    except ValueError:
        raise InputError(f"{label} must be numeric")
    if not math.isfinite(value):
        raise InputError(f"{label} must be finite")
    # Keep integral input integral in the JSON where practical.
    if value.is_integer() and not any(c in raw.lower() for c in (".", "e")):
        return int(value)
    return value


def integer(text, label):
    value = number(text, label)
    if isinstance(value, float) and not value.is_integer():
        raise InputError(f"{label} must be an integer")
    return int(value)


def read_parts(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames
            if not fields:
                raise InputError("CSV is empty or has no header")
            required = {"name", "length", "width", "qty"}
            missing = sorted(required - set(fields))
            if missing:
                raise InputError("missing CSV column(s): " + ", ".join(missing))
            rows = list(reader)
    except OSError as exc:
        raise InputError(f"cannot read parts CSV: {exc}")
    if not rows:
        raise InputError("CSV contains no parts")

    parts = []
    ordinal = 0
    for row_number, row in enumerate(rows, 2):
        # A short row is represented by None values by DictReader.
        for col in ("name", "length", "width", "qty"):
            if row.get(col) is None:
                raise InputError(f"row {row_number}: missing value for {col}")
        length = number(row.get("length"), f"row {row_number} length")
        width = number(row.get("width"), f"row {row_number} width")
        qty = integer(row.get("qty"), f"row {row_number} qty")
        if length <= 0 or width <= 0:
            raise InputError(f"row {row_number}: dimensions must be positive")
        if qty < 1:
            raise InputError(f"row {row_number}: qty must be at least 1")
        grain_text = row.get("grain") if "grain" in fields else "0"
        grain = integer(grain_text, f"row {row_number} grain")
        if grain not in (0, 1):
            raise InputError(f"row {row_number}: grain must be 0 or 1")
        for _ in range(qty):
            parts.append(Part(str(row.get("name")), length, width, grain, ordinal))
            ordinal += 1
    if not parts:
        raise InputError("CSV contains no part instances")
    return parts


def as_float(value):
    return float(value)


def orientations(part, allow_rotate):
    """Return (length, width, rotated) candidates in deterministic preference order."""
    candidates = [(part.length, part.width, False)]
    if allow_rotate and part.grain != 1 and part.length != part.width:
        candidates.append((part.width, part.length, True))
    # For a new shelf, a short vertical side generally packs best.  Stable ties
    # retain the unrotated choice, which also makes results easy to reproduce.
    return candidates


def fits(l, w, sheet_l, sheet_w):
    return as_float(l) <= as_float(sheet_l) + 1e-9 and as_float(w) <= as_float(sheet_w) + 1e-9


def pack(parts, sheet_l, sheet_w, kerf, allow_rotate, sort_mode):
    # Several standard FFD orderings are tried by the caller.  All use stable
    # source order as the final tie-breaker.
    if sort_mode == "area":
        ordered = sorted(parts, key=lambda p: (-as_float(p.length) * as_float(p.width), -max(as_float(p.length), as_float(p.width)), p.ordinal))
    elif sort_mode == "long":
        ordered = sorted(parts, key=lambda p: (-max(as_float(p.length), as_float(p.width)), -min(as_float(p.length), as_float(p.width)), p.ordinal))
    else:
        ordered = sorted(parts, key=lambda p: (-min(as_float(p.length), as_float(p.width)), -max(as_float(p.length), as_float(p.width)), p.ordinal))

    sheets = []
    L, W, K = as_float(sheet_l), as_float(sheet_w), as_float(kerf)
    for part in ordered:
        # Candidate orientations that fit the whole sheet.  This check also
        # prevents an impossible part from being silently skipped forever.
        choices = [(as_float(l), as_float(w), rot) for l, w, rot in orientations(part, allow_rotate) if fits(l, w, L, W)]
        if not choices:
            raise InputError(f"part {part.name!r} fits in neither allowed orientation")

        placed = False
        # First fit: sheets, then shelves from bottom to top.
        for sheet in sheets:
            for shelf in sheet.shelves:
                usable = []
                for l, w, rot in choices:
                    if w <= shelf.height + 1e-9 and shelf.next_x + l <= L + 1e-9:
                        usable.append((l, w, rot))
                if usable:
                    # Prefer the candidate leaving the least horizontal slack;
                    # ties prefer the shorter vertical side and then unrotated.
                    l, w, rot = min(usable, key=lambda c: (L - (shelf.next_x + c[0]), c[1], c[2]))
                    x = shelf.next_x
                    y = shelf.y
                    sheet.placements.append({"name": part.name, "x": x, "y": y, "length": l, "width": w, "rotated": bool(l == part.width)})
                    shelf.next_x = x + l + K
                    placed = True
                    break
            if placed:
                break
            # A new shelf can be opened on this sheet before moving to a new sheet.
            if sheet.next_y < W + 1e-9:
                new_choices = sorted(choices, key=lambda c: (c[1], -c[0], c[2]))
                for l, w, rot in new_choices:
                    if sheet.next_y + w <= W + 1e-9:
                        y = sheet.next_y
                        shelf = Shelf(y=y, height=w, next_x=l + K)
                        sheet.shelves.append(shelf)
                        sheet.next_y = y + w + K
                        sheet.placements.append({"name": part.name, "x": 0.0, "y": y, "length": l, "width": w, "rotated": bool(l == part.width)})
                        placed = True
                        break
                if placed:
                    break
        if not placed:
            # The item was known to fit an empty sheet, so this is always safe.
            l, w, rot = min(choices, key=lambda c: (c[1], -c[0], c[2]))
            shelf = Shelf(y=0.0, height=w, next_x=l + K)
            sheets.append(Sheet(shelves=[shelf], next_y=w + K, placements=[{"name": part.name, "x": 0.0, "y": 0.0, "length": l, "width": w, "rotated": bool(l == part.width)}]))
    return sheets


def clean_number(value):
    # Coordinates are floats internally.  Avoid noisy integral .0 values and
    # normalize negative zero for stable, readable output.
    if abs(value) < 1e-12:
        return 0
    if abs(value - round(value)) < 1e-12:
        return int(round(value))
    return value


def make_plan(parts, sheet_l, sheet_w, kerf, allow_rotate):
    attempts = []
    for mode in ("area", "long", "short"):
        candidate = pack(parts, sheet_l, sheet_w, kerf, allow_rotate, mode)
        # Fewer sheets is primary; fewer shelves and then source-stable area are
        # deterministic tie-breaks.  This remains a first-fit shelf plan.
        attempts.append(candidate)
    sheets = min(attempts, key=lambda ss: (len(ss), sum(len(s.shelves) for s in ss), sum(len(s.placements) for s in ss)))
    for sheet in sheets:
        for placement in sheet.placements:
            placement["x"] = clean_number(placement["x"])
            placement["y"] = clean_number(placement["y"])
            placement["length"] = clean_number(placement["length"])
            placement["width"] = clean_number(placement["width"])
    used_area = sum(as_float(p.length) * as_float(p.width) for p in parts)
    capacity = len(sheets) * as_float(sheet_l) * as_float(sheet_w)
    waste = round(100.0 * (1.0 - used_area / capacity), 2)
    if waste == -0.0:
        waste = 0.0
    return {
        "sheet": {"length": sheet_l, "width": sheet_w},
        "kerf": kerf,
        "sheets": [{"index": i, "placements": s.placements} for i, s in enumerate(sheets, 1)],
        "summary": {"sheets": len(sheets), "parts": len(parts), "used_area": clean_number(used_area), "waste_pct": waste},
    }


def parse_sheet(text):
    if not isinstance(text, str) or text.count("x") + text.count("X") != 1:
        raise InputError("--sheet must be positive LxW")
    left, right = text.replace("X", "x").split("x")
    length = number(left, "sheet length")
    width = number(right, "sheet width")
    if length <= 0 or width <= 0:
        raise InputError("--sheet dimensions must be positive")
    return length, width


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan rectangular parts onto CNC sheets")
    parser.add_argument("--parts", required=True, help="input CSV with name,length,width,qty[,grain]")
    parser.add_argument("--sheet", required=True, help="sheet size as LxW")
    parser.add_argument("--kerf", required=True, help="non-negative cut gap")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--no-rotate", action="store_true", help="forbid rotation for every part")
    args = parser.parse_args(argv)
    try:
        sheet_l, sheet_w = parse_sheet(args.sheet)
        kerf = number(args.kerf, "kerf")
        if kerf < 0:
            raise InputError("kerf must be non-negative")
        parts = read_parts(args.parts)
        plan = make_plan(parts, sheet_l, sheet_w, kerf, not args.no_rotate)
        # Validate before creating the destination, so every invalid input path
        # leaves no newly-created output behind.
        parent = os.path.dirname(os.path.abspath(args.out))
        if not os.path.isdir(parent):
            raise InputError(f"output directory does not exist: {parent}")
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(plan, handle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            handle.write("\n")
    except (InputError, OSError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
