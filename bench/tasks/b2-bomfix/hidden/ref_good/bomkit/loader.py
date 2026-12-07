"""CSV loading and locale-friendly numeric and unit parsing."""
import csv
from decimal import Decimal
from .model import BomLine

_UNITS = {"mm": Decimal("1"), "cm": Decimal("10"), "m": Decimal("1000")}
_REQUIRED = ("parent", "child", "quantity", "unit")


def parse_number(value):
    """Parse decimal-comma and grouped numeric text without binary floats."""
    text = str(value).strip().replace(" ", "")
    if not text:
        raise ValueError("empty number")
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    return Decimal(text)


def normalise_unit(unit):
    """Validate and lower-case one supported metric unit."""
    result = str(unit).strip().lower()
    if result not in _UNITS:
        raise ValueError("unknown unit: " + result)
    return result


def to_mm(value, unit):
    """Convert a numeric length in mm, cm, or m to millimetres."""
    unit = normalise_unit(unit)
    return parse_number(value) * _UNITS[unit]


def _field(row, name, line_number):
    value = row.get(name)
    if value is None or not str(value).strip():
        raise ValueError("missing {} on CSV line {}".format(name, line_number))
    return str(value).strip()


def _validate_headers(fieldnames):
    if not fieldnames:
        raise ValueError("BOM CSV has no header")
    missing = [name for name in _REQUIRED if name not in fieldnames]
    if missing:
        raise ValueError("BOM missing columns: " + ", ".join(missing))


def load_bom(path):
    """Read parent, child, quantity and unit columns from a BOM CSV."""
    result = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        _validate_headers(reader.fieldnames)
        for line_number, row in enumerate(reader, 2):
            parent = _field(row, "parent", line_number)
            child = _field(row, "child", line_number)
            unit = normalise_unit(_field(row, "unit", line_number))
            quantity = to_mm(_field(row, "quantity", line_number), unit)
            result.append(BomLine(parent, child, quantity, unit))
    return result


def load_bom_text(text):
    """Convenience parser for a CSV string used by small integrations."""
    rows = list(csv.DictReader(text.splitlines()))
    _validate_headers(rows[0].keys() if rows else None)
    result = []
    for line_number, row in enumerate(rows, 2):
        unit = normalise_unit(_field(row, "unit", line_number))
        result.append(BomLine(
            _field(row, "parent", line_number), _field(row, "child", line_number),
            to_mm(_field(row, "quantity", line_number), unit), unit))
    return result


def supported_units():
    """Return supported units in stable display order."""
    return tuple(_UNITS)
