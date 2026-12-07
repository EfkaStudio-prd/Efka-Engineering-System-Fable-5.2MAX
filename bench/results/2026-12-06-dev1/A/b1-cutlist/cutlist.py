#!/usr/bin/env python3
"""Deterministic first-fit-decreasing shelf packer for rectangular sheet parts."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable, TextIO


REQUIRED_COLUMNS = ("name", "length", "width", "qty")


class InputError(ValueError):
    """An input cannot be planned."""


def number(value: str, label: str, *, positive: bool = False, nonnegative: bool = False) -> Decimal:
    if not isinstance(value, str):
        raise InputError(f"{label} must be numeric")
    text = value.strip()
    if not text:
        raise InputError(f"{label} must be numeric")
    try:
        result = Decimal(text)
    except (InvalidOperation, ValueError):
        raise InputError(f"{label} must be numeric") from None
    if not result.is_finite():
        raise InputError(f"{label} must be finite")
    if positive and result <= 0:
        raise InputError(f"{label} must be greater than zero")
    if nonnegative and result < 0:
        raise InputError(f"{label} must be non-negative")
    return result


def integer_quantity(value: str, label: str) -> int:
    parsed = number(value, label)
    if parsed != parsed.to_integral_value() or parsed < 1:
        raise InputError(f"{label} must be an integer of at least 1")
    return int(parsed)


def parse_sheet(value: str) -> tuple[Decimal, Decimal]:
    pieces = value.strip().lower().split("x")
    if len(pieces) != 2 or not pieces[0] or not pieces[1]:
        raise InputError("--sheet must be in positive LxW form")
    length = number(pieces[0], "sheet length", positive=True)
    width = number(pieces[1], "sheet width", positive=True)
    return length, width


def csv_parts(handle: TextIO, *, no_rotate: bool) -> list["Part"]:
    try:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise InputError("CSV is empty")
        fields = {field.strip() for field in reader.fieldnames if field is not None}
        missing = [field for field in REQUIRED_COLUMNS if field not in fields]
        if missing:
            raise InputError("CSV missing column(s): " + ", ".join(missing))

        parts: list[Part] = []
        serial = 0
        for row_number, row in enumerate(reader, start=2):
            # Completely blank lines are harmless CSV whitespace, not part instances.
            if not any((value or "").strip() for value in row.values() if value is not None):
                continue
            try:
                name = row.get("name")
                if name is None:
                    raise InputError("missing name")
                length = number(row.get("length", ""), f"row {row_number} length", positive=True)
                width = number(row.get("width", ""), f"row {row_number} width", positive=True)
                qty = integer_quantity(row.get("qty", ""), f"row {row_number} quantity")
                grain_text = (row.get("grain") or "0").strip()
                grain = number(grain_text, f"row {row_number} grain") if grain_text else Decimal(0)
                if grain not in (Decimal(0), Decimal(1)):
                    raise InputError(f"row {row_number} grain must be 0 or 1")
            except TypeError:
                raise InputError(f"row {row_number} is malformed") from None
            for instance in range(qty):
                parts.append(Part(name=name, length=length, width=width,
                                  grain=grain == 1, serial=serial))
                serial += 1
        if not parts:
            raise InputError("CSV contains no part instances")
        return parts
    except csv.Error as exc:
        raise InputError(f"invalid CSV: {exc}") from None


@dataclass(frozen=True)
class Part:
    name: str
    length: Decimal
    width: Decimal
    grain: bool
    serial: int

    @property
    def area(self) -> Decimal:
        return self.length * self.width


@dataclass
class Placement:
    part: Part
    x: Decimal
    y: Decimal
    length: Decimal
    width: Decimal
    rotated: bool

    def as_json(self) -> dict[str, object]:
        return {
            "name": self.part.name,
            "x": serial_number(self.x),
            "y": serial_number(self.y),
            "length": serial_number(self.length),
            "width": serial_number(self.width),
            "rotated": self.rotated,
        }


@dataclass
class Shelf:
    y: Decimal
    height: Decimal
    cursor: Decimal = Decimal(0)
    placements: list[Placement] = field(default_factory=list)


@dataclass
class Sheet:
    shelves: list[Shelf] = field(default_factory=list)

    def placements(self) -> Iterable[Placement]:
        for shelf in self.shelves:
            yield from shelf.placements


def orientations(part: Part, *, no_rotate: bool, preference: str) -> list[tuple[Decimal, Decimal, bool]]:
    # rotated is an actual dimension swap. For a square, the literal output flag
    # also remains true because its placed length equals the CSV width.
    base = [(part.length, part.width, False)]
    if not no_rotate and not part.grain:
        base.append((part.width, part.length, True))
    if len(base) == 1:
        return base
    if preference == "short-width":
        return sorted(base, key=lambda item: (item[1], item[0], item[2]))
    if preference == "long-width":
        return sorted(base, key=lambda item: (-item[1], -item[0], item[2]))
    return base


def plan_once(parts: list[Part], sheet_length: Decimal, sheet_width: Decimal,
              kerf: Decimal, *, no_rotate: bool, order_mode: str,
              orientation_mode: str) -> list[Sheet] | None:
    if order_mode == "area":
        ordered = sorted(parts, key=lambda p: (-p.area, -max(p.length, p.width), p.serial))
    elif order_mode == "longest":
        ordered = sorted(parts, key=lambda p: (-max(p.length, p.width), -p.area, p.serial))
    elif order_mode == "width":
        ordered = sorted(parts, key=lambda p: (-p.width, -p.length, p.serial))
    else:
        ordered = sorted(parts, key=lambda p: (-max(p.length, p.width), -p.area, p.serial))

    sheets: list[Sheet] = []
    for part in ordered:
        placed = False
        opts = orientations(part, no_rotate=no_rotate, preference=orientation_mode)
        for sheet in sheets:
            for shelf in sheet.shelves:
                for placed_length, placed_width, rotated in opts:
                    if (placed_length <= sheet_length and placed_width <= shelf.height
                            and shelf.cursor + placed_length <= sheet_length):
                        shelf.placements.append(Placement(part, shelf.cursor, shelf.y,
                                                          placed_length, placed_width,
                                                          rotated or (placed_length == part.width)))
                        shelf.cursor += placed_length + kerf
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break
        if placed:
            continue

        # Append one new shelf to the first sheet where it fits vertically.
        for sheet in sheets:
            y = (sheet.shelves[-1].y + sheet.shelves[-1].height + kerf
                 if sheet.shelves else Decimal(0))
            for placed_length, placed_width, rotated in opts:
                if placed_length <= sheet_length and placed_width <= sheet_width and y + placed_width <= sheet_width:
                    shelf = Shelf(y=y, height=placed_width)
                    shelf.placements.append(Placement(part, Decimal(0), y,
                                                      placed_length, placed_width,
                                                      rotated or (placed_length == part.width)))
                    shelf.cursor = placed_length + kerf
                    sheet.shelves.append(shelf)
                    placed = True
                    break
            if placed:
                break
        if placed:
            continue

        for placed_length, placed_width, rotated in opts:
            if placed_length <= sheet_length and placed_width <= sheet_width:
                shelf = Shelf(y=Decimal(0), height=placed_width)
                shelf.placements.append(Placement(part, Decimal(0), Decimal(0),
                                                  placed_length, placed_width,
                                                  rotated or (placed_length == part.width)))
                shelf.cursor = placed_length + kerf
                sheets.append(Sheet([shelf]))
                placed = True
                break
        if not placed:
            return None
    return sheets


def plan(parts: list[Part], sheet_length: Decimal, sheet_width: Decimal,
         kerf: Decimal, *, no_rotate: bool) -> list[Sheet]:
    # Trying a small fixed set of FFD orders/orientation preferences improves
    # sheet use while preserving deterministic, simple shelf packing.
    candidates: list[list[Sheet]] = []
    for order_mode in ("area", "longest", "width"):
        for orientation_mode in ("short-width", "original", "long-width"):
            result = plan_once(parts, sheet_length, sheet_width, kerf,
                               no_rotate=no_rotate, order_mode=order_mode,
                               orientation_mode=orientation_mode)
            if result is not None:
                candidates.append(result)
    if not candidates:
        raise InputError("a part fits in neither allowed orientation")

    def signature(sheets: list[Sheet]) -> tuple:
        return tuple((p.part.serial, serial_number(p.x), serial_number(p.y),
                      serial_number(p.length), serial_number(p.width))
                     for sheet in sheets for p in sheet.placements())

    return min(candidates, key=lambda result: (len(result), signature(result)))


def serial_number(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def output_data(sheets: list[Sheet], parts: list[Part], sheet_length: Decimal,
                sheet_width: Decimal, kerf: Decimal) -> dict[str, object]:
    used_area = sum((part.area for part in parts), Decimal(0))
    total_area = Decimal(len(sheets)) * sheet_length * sheet_width
    waste = (Decimal(100) * (Decimal(1) - used_area / total_area)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "sheet": {"length": serial_number(sheet_length), "width": serial_number(sheet_width)},
        "kerf": serial_number(kerf),
        "sheets": [
            {"index": index, "placements": [placement.as_json() for placement in sheet.placements()]}
            for index, sheet in enumerate(sheets, start=1)
        ],
        "summary": {
            "sheets": len(sheets),
            "parts": len(parts),
            "used_area": serial_number(used_area),
            "waste_pct": serial_number(waste),
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Plan rectangular parts on CNC sheets.")
    parser.add_argument("--parts", required=True, help="input CSV path")
    parser.add_argument("--sheet", required=True, metavar="LxW", help="sheet dimensions, e.g. 2440x1220")
    parser.add_argument("--kerf", required=True, help="non-negative cut gap")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--no-rotate", action="store_true", help="disable rotation for every part")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        sheet_length, sheet_width = parse_sheet(args.sheet)
        kerf = number(args.kerf, "--kerf", nonnegative=True)
        with open(args.parts, "r", newline="", encoding="utf-8") as handle:
            parts = csv_parts(handle, no_rotate=args.no_rotate)
        for part in parts:
            allowed = orientations(part, no_rotate=args.no_rotate, preference="original")
            if not any(length <= sheet_length and width <= sheet_width for length, width, _ in allowed):
                raise InputError(f"part {part.name!r} fits in neither allowed orientation")
        sheets = plan(parts, sheet_length, sheet_width, kerf, no_rotate=args.no_rotate)
        data = output_data(sheets, parts, sheet_length, sheet_width, kerf)
        # Only open/create the requested output after all input and planning checks pass.
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
    except (OSError, InputError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
