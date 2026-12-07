#!/usr/bin/env python3
"""Deterministic first-fit-decreasing shelf packer for sheet goods."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable


REQUIRED_COLUMNS = ("name", "length", "width", "qty")


class InputError(ValueError):
    """An input cannot be planned safely."""


@dataclass(frozen=True)
class Part:
    name: str
    length: Decimal
    width: Decimal
    grain: int
    ordinal: int

    @property
    def area(self) -> Decimal:
        return self.length * self.width


@dataclass
class Shelf:
    y: Decimal
    height: Decimal
    next_x: Decimal = Decimal("0")


@dataclass
class Sheet:
    shelves: list[Shelf]
    placements: list[dict[str, Any]]


def parse_decimal(value: str, label: str) -> Decimal:
    text = value.strip()
    if not text:
        raise InputError(f"{label} is empty")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise InputError(f"{label} must be numeric") from exc
    if not number.is_finite():
        raise InputError(f"{label} must be finite")
    return number


def parse_sheet(value: str) -> tuple[Decimal, Decimal]:
    pieces = value.lower().split("x")
    if len(pieces) != 2:
        raise InputError("--sheet must be positive LxW")
    length = parse_decimal(pieces[0], "sheet length")
    width = parse_decimal(pieces[1], "sheet width")
    if length <= 0 or width <= 0:
        raise InputError("--sheet dimensions must be positive")
    return length, width


def parse_csv(path: Path) -> list[Part]:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise InputError("CSV is empty or has no header")
            missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
            if missing:
                raise InputError("CSV is missing column(s): " + ", ".join(missing))
            parts: list[Part] = []
            ordinal = 0
            for row_number, row in enumerate(reader, start=2):
                # Completely blank rows are harmless; all other rows are records.
                if row.get("name") is None and all((value or "").strip() == "" for value in row.values()):
                    continue
                name = row.get("name", "")
                if name is None:
                    raise InputError(f"row {row_number}: name is missing")
                length = parse_decimal(row.get("length", ""), f"row {row_number} length")
                width = parse_decimal(row.get("width", ""), f"row {row_number} width")
                qty_decimal = parse_decimal(row.get("qty", ""), f"row {row_number} quantity")
                grain_decimal = parse_decimal(row.get("grain") or "0", f"row {row_number} grain")
                if length <= 0 or width <= 0:
                    raise InputError(f"row {row_number}: dimensions must be positive")
                if qty_decimal < 1 or qty_decimal != qty_decimal.to_integral_value():
                    raise InputError(f"row {row_number}: quantity must be a positive integer")
                if grain_decimal not in (Decimal(0), Decimal(1)):
                    raise InputError(f"row {row_number}: grain must be 0 or 1")
                qty = int(qty_decimal)
                for _ in range(qty):
                    parts.append(Part(name=name, length=length, width=width,
                                      grain=int(grain_decimal), ordinal=ordinal))
                    ordinal += 1
            if not parts:
                raise InputError("CSV has no part instances")
            return parts
    except FileNotFoundError as exc:
        raise InputError(f"input CSV not found: {path}") from exc
    except OSError as exc:
        raise InputError(f"cannot read input CSV: {exc}") from exc


def orientations(part: Part, allow_rotate: bool) -> list[tuple[Decimal, Decimal, bool]]:
    result = [(part.length, part.width, False)]
    if allow_rotate and part.grain == 0 and part.length != part.width:
        result.append((part.width, part.length, True))
    return result


def fits_sheet(part: Part, sheet_length: Decimal, sheet_width: Decimal,
               allow_rotate: bool) -> bool:
    return any(length <= sheet_length and width <= sheet_width
               for length, width, _ in orientations(part, allow_rotate))


def place_part(part: Part, sheets: list[Sheet], sheet_length: Decimal,
               sheet_width: Decimal, kerf: Decimal, allow_rotate: bool) -> None:
    """Place one part in the first shelf that can accept it, then a new shelf."""
    choices = orientations(part, allow_rotate)
    # First-fit decreasing shelf placement. Within a shelf, prefer the orientation
    # leaving the least horizontal space; ties retain the unrotated orientation.
    for sheet in sheets:
        candidates: list[tuple[Decimal, int, Decimal, Decimal, bool]] = []
        for shelf_index, shelf in enumerate(sheet.shelves):
            for length, width, rotated in choices:
                if (width <= shelf.height and shelf.next_x + length <= sheet_length
                        and shelf.y + shelf.height <= sheet_width):
                    remaining = sheet_length - (shelf.next_x + length)
                    candidates.append((remaining, shelf_index, length, width, rotated))
        if candidates:
            _, shelf_index, length, width, rotated = min(
                candidates, key=lambda item: (item[0], item[1], item[4]))
            shelf = sheet.shelves[shelf_index]
            x = shelf.next_x
            sheet.placements.append({
                "name": part.name,
                "x": x,
                "y": shelf.y,
                "length": length,
                "width": width,
                "rotated": rotated,
            })
            shelf.next_x += length + kerf
            return

        # A new shelf can begin after the existing shelves. Choose the shortest
        # allowed orientation so more shelves can fit vertically.
        if sheet.shelves:
            last = sheet.shelves[-1]
            y = last.y + last.height + kerf
        else:
            y = Decimal("0")
        new_choices = [(length, width, rotated) for length, width, rotated in choices
                       if length <= sheet_length and y + width <= sheet_width]
        if new_choices:
            length, width, rotated = min(new_choices, key=lambda item: (item[1], item[2]))
            sheet.shelves.append(Shelf(y=y, height=width, next_x=length + kerf))
            sheet.placements.append({
                "name": part.name,
                "x": Decimal("0"),
                "y": y,
                "length": length,
                "width": width,
                "rotated": rotated,
            })
            return

    sheets.append(Sheet(shelves=[], placements=[]))
    place_part(part, sheets, sheet_length, sheet_width, kerf, allow_rotate)


def clean_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    # JSON numeric output is kept compact and stable. Decimal -> float is only
    # used for non-integral values because the standard JSON encoder has no
    # Decimal support.
    return float(value)


def build_plan(parts: list[Part], sheet_length: Decimal, sheet_width: Decimal,
               kerf: Decimal, allow_rotate: bool) -> dict[str, Any]:
    for part in parts:
        if not fits_sheet(part, sheet_length, sheet_width, allow_rotate):
            raise InputError(f"part {part.name!r} fits in neither allowed orientation")

    # Stable keys make placement order independent of hash randomization and
    # preserve CSV order for exact ties.
    ordered = sorted(parts, key=lambda part: (-part.area, -max(part.length, part.width),
                                               -min(part.length, part.width), part.ordinal))
    sheets: list[Sheet] = []
    for part in ordered:
        place_part(part, sheets, sheet_length, sheet_width, kerf, allow_rotate)

    used_area = sum((part.area for part in parts), Decimal("0"))
    total_area = Decimal(len(sheets)) * sheet_length * sheet_width
    waste = Decimal("100") * (Decimal("1") - used_area / total_area)
    waste = waste.quantize(Decimal("0.01"))
    output_sheets = []
    for index, sheet in enumerate(sheets, start=1):
        placements = []
        for placement in sheet.placements:
            placements.append({
                key: (clean_number(value) if isinstance(value, Decimal) else value)
                for key, value in placement.items()
            })
        output_sheets.append({"index": index, "placements": placements})
    return {
        "sheet": {"length": clean_number(sheet_length), "width": clean_number(sheet_width)},
        "kerf": clean_number(kerf),
        "sheets": output_sheets,
        "summary": {
            "sheets": len(sheets),
            "parts": len(parts),
            "used_area": clean_number(used_area),
            "waste_pct": clean_number(waste),
        },
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan CNC sheet cuts with a deterministic shelf packer.")
    parser.add_argument("--parts", required=True, help="CSV file with name,length,width,qty,grain columns")
    parser.add_argument("--sheet", required=True, help="sheet size as positive LxW")
    parser.add_argument("--kerf", required=True, help="non-negative cut kerf")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--no-rotate", action="store_true", help="forbid rotation for every part")
    args = parser.parse_args(argv)
    try:
        sheet_length, sheet_width = parse_sheet(args.sheet)
        kerf = parse_decimal(args.kerf, "kerf")
        if kerf < 0:
            raise InputError("kerf must be non-negative")
        parts = parse_csv(Path(args.parts))
        plan = build_plan(parts, sheet_length, sheet_width, kerf, not args.no_rotate)
        output = Path(args.out)
        output.write_text(json.dumps(plan, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    except (InputError, OSError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
