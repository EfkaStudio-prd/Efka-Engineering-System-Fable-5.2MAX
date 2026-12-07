#!/usr/bin/env python3
"""Deterministic first-fit-decreasing shelf packer for rectangular sheet parts."""

import argparse
import csv
import json
import math
import os
import sys
from dataclasses import dataclass


class InputError(ValueError):
    pass


def fail(message: str) -> None:
    raise InputError(message)


def number(text: str, label: str) -> float:
    try:
        value = float(text)
    except (TypeError, ValueError):
        fail(f"invalid {label}: {text!r}")
    if not math.isfinite(value):
        fail(f"invalid {label}: {text!r}")
    return value


def positive_number(text: str, label: str) -> float:
    value = number(text, label)
    if value <= 0:
        fail(f"{label} must be positive")
    return value


def parse_sheet(text: str) -> tuple[float, float]:
    if not isinstance(text, str) or text.count("x") != 1:
        fail("--sheet must be in LxW form")
    left, right = text.split("x")
    if not left or not right:
        fail("--sheet must be in LxW form")
    return positive_number(left, "sheet length"), positive_number(right, "sheet width")


def parse_quantity(text: str, row_number: int) -> int:
    value = number(text, f"quantity on row {row_number}")
    if value < 1 or not value.is_integer():
        fail(f"quantity on row {row_number} must be an integer at least 1")
    return int(value)


def output_number(value: float):
    """Keep integral values readable while retaining decimal dimensions."""
    if value == 0:
        return 0
    if value.is_integer():
        return int(value)
    return value


@dataclass(frozen=True)
class Part:
    name: str
    length: float
    width: float
    grain: int
    instance: int


@dataclass
class Shelf:
    y: float
    height: float
    next_x: float = 0.0


@dataclass
class Sheet:
    shelves: list
    placements: list


def orientations(part: Part, allow_rotate: bool):
    # The first option is the CSV orientation.  A square is not needlessly
    # rotated, which also keeps grain-restricted parts genuinely unrotated.
    result = [(part.length, part.width, False)]
    if allow_rotate and part.grain != 1 and part.length != part.width:
        result.append((part.width, part.length, True))
    return result


def choose_existing(shelf: Shelf, part: Part, sheet_length: float, allow_rotate: bool, kerf: float):
    choices = []
    remaining = sheet_length - shelf.next_x
    for length, width, rotated in orientations(part, allow_rotate):
        if width <= shelf.height and length <= remaining + 1e-9:
            choices.append((length, width, rotated))
    if not choices:
        return None
    # Preserve the most horizontal room; ties retain the CSV orientation.
    return min(choices, key=lambda o: (o[0], o[2]))


def choose_new(part: Part, sheet_length: float, sheet_width: float, y: float, allow_rotate, kerf: float):
    choices = []
    for length, width, rotated in orientations(part, allow_rotate):
        if length <= sheet_length + 1e-9 and y + width <= sheet_width + 1e-9:
            choices.append((length, width, rotated))
    if not choices:
        return None
    # A short shelf preserves sheet height; use the CSV orientation as a tie-break.
    return min(choices, key=lambda o: (o[1], o[0], o[2]))


def pack(parts, sheet_length: float, sheet_width: float, kerf: float, allow_rotate: bool):
    sheets: list[Sheet] = []
    for part in parts:
        placed = False
        # First fit: sheets and then shelves are visited in creation order.
        for sheet in sheets:
            for shelf in sheet.shelves:
                choice = choose_existing(shelf, part, sheet_length, allow_rotate, kerf)
                if choice is None:
                    continue
                length, width, rotated = choice
                x = shelf.next_x
                shelf.next_x = x + length + kerf
                sheet.placements.append({
                    "name": part.name,
                    "x": output_number(x),
                    "y": output_number(shelf.y),
                    "length": output_number(length),
                    "width": output_number(width),
                    "rotated": bool(rotated),
                })
                placed = True
                break
            if placed:
                break
        if placed:
            continue

        # No existing shelf accepted it.  Start a shelf on the first sheet
        # with enough remaining height, or open a new sheet.
        for sheet in sheets:
            y = 0.0 if not sheet.shelves else sheet.shelves[-1].y + sheet.shelves[-1].height + kerf
            choice = choose_new(part, sheet_length, sheet_width, y, allow_rotate, kerf)
            if choice is None:
                continue
            length, width, rotated = choice
            shelf = Shelf(y=y, height=width, next_x=length + kerf)
            sheet.shelves.append(shelf)
            sheet.placements.append({
                "name": part.name,
                "x": 0,
                "y": output_number(y),
                "length": output_number(length),
                "width": output_number(width),
                "rotated": bool(rotated),
            })
            placed = True
            break
        if not placed:
            # Validation guarantees an individual part fits; this only means
            # another sheet is required.
            choice = choose_new(part, sheet_length, sheet_width, 0.0, allow_rotate, kerf)
            if choice is None:
                fail(f"part {part.name!r} fits in neither allowed orientation")
            length, width, rotated = choice
            shelf = Shelf(y=0.0, height=width, next_x=length + kerf)
            sheet = Sheet(shelves=[shelf], placements=[{
                "name": part.name,
                "x": 0,
                "y": 0,
                "length": output_number(length),
                "width": output_number(width),
                "rotated": bool(rotated),
            }])
            sheets.append(sheet)
    return sheets


def read_parts(path: str, sheet_length: float, sheet_width: float, allow_rotate: bool):
    try:
        with open(path, "r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                fail("empty CSV")
            required = {"name", "length", "width", "qty"}
            missing = sorted(required - set(reader.fieldnames))
            if missing:
                fail("missing CSV column(s): " + ", ".join(missing))
            parts = []
            instance = 0
            for row_number, row in enumerate(reader, start=2):
                if row.get("name") is None or row.get("name") == "":
                    fail(f"missing name on row {row_number}")
                length = positive_number(row.get("length"), f"length on row {row_number}")
                width = positive_number(row.get("width"), f"width on row {row_number}")
                qty = parse_quantity(row.get("qty"), row_number)
                grain_text = row.get("grain", "0")
                if grain_text is None or grain_text.strip() == "":
                    grain = 0
                else:
                    grain_value = number(grain_text, f"grain on row {row_number}")
                    grain = grain_value
                if length > sheet_length and width > sheet_length:
                    fail(f"part {row['name']!r} fits in neither allowed orientation")
                if (grain == 1 or not allow_rotate) and (length > sheet_length or width > sheet_width):
                    fail(f"part {row['name']!r} fits in neither allowed orientation")
                if grain != 1 and allow_rotate and not ((length <= sheet_length and width <= sheet_width) or (width <= sheet_length and length <= sheet_width)):
                    fail(f"part {row['name']!r} fits in neither allowed orientation")
                for _ in range(qty):
                    parts.append(Part(row["name"], length, width, grain, instance))
                    instance += 1
            if not parts:
                fail("empty CSV")
            return parts
    except FileNotFoundError:
        fail(f"input CSV not found: {path}")
    except UnicodeDecodeError:
        fail("CSV is not UTF-8")
    except csv.Error as exc:
        fail(f"invalid CSV: {exc}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan rectangular parts on CNC sheets.")
    parser.add_argument("--parts", required=True, help="input CSV with name,length,width,qty[,grain]")
    parser.add_argument("--sheet", required=True, help="sheet dimensions as lengthxwidth")
    parser.add_argument("--kerf", required=True, help="non-negative separation between cuts")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--no-rotate", action="store_true", help="disable rotation for all parts")
    args = parser.parse_args(argv)
    try:
        sheet_length, sheet_width = parse_sheet(args.sheet)
        kerf = number(args.kerf, "kerf")
        if kerf < 0:
            fail("kerf must be non-negative")
        parts = read_parts(args.parts, sheet_length, sheet_width, not args.no_rotate)
        # Larger pieces first; all tie-breakers are stable and input-derived.
        parts.sort(key=lambda p: (-p.length * p.width, -max(p.length, p.width), p.name, p.instance))
        sheets = pack(parts, sheet_length, sheet_width, kerf, not args.no_rotate)
        used_area = sum(p.length * p.width for p in parts)
        total_area = len(sheets) * sheet_length * sheet_width
        waste = round(100.0 * (1.0 - used_area / total_area), 2)
        document = {
            "sheet": {"length": output_number(sheet_length), "width": output_number(sheet_width)},
            "kerf": output_number(kerf),
            "sheets": [{"index": i, "placements": sheet.placements} for i, sheet in enumerate(sheets, start=1)],
            "summary": {
                "sheets": len(sheets),
                "parts": len(parts),
                "used_area": output_number(used_area),
                "waste_pct": waste,
            },
        }
        # Only create/truncate the output after every input and packing check succeeds.
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(document, handle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            handle.write("\n")
        return 0
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
