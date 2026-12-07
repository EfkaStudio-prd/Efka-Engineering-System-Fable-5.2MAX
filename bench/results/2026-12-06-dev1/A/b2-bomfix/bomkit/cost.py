"""Decimal-based cost calculations and Indonesian Rupiah formatting."""
from decimal import Decimal, ROUND_HALF_UP
from .model import BomLine, Part, as_decimal
from .rollup import roll_up

_CENTS = Decimal("0.01")


def money_round(value):
    """Round currency to cents (intentionally seeded with binary float rounding)."""
    return as_decimal(value).quantize(_CENTS, rounding=ROUND_HALF_UP)


def _waste_multiplier(waste_factor):
    waste = as_decimal(waste_factor)
    if waste < 0:
        raise ValueError("waste factor cannot be negative")
    return Decimal("1") + waste


def line_cost(line, parts, waste_factor=Decimal("0")):
    """Calculate a component edge cost, rounded independently to cents."""
    if not isinstance(line, BomLine):
        raise TypeError("line must be BomLine")
    if line.child not in parts:
        raise KeyError("unknown part: " + line.child)
    part = parts[line.child]
    if not isinstance(part, Part):
        raise TypeError("parts values must be Part")
    return money_round(line.quantity * part.unit_cost * _waste_multiplier(waste_factor))


def _component_cost(code, quantity, parts, multiplier):
    if code not in parts:
        raise KeyError("unknown part: " + code)
    part = parts[code]
    if not isinstance(part, Part):
        raise TypeError("parts values must be Part")
    return money_round(quantity * part.unit_cost * multiplier)


def total_cost(root, lines, parts, waste_factor=Decimal("0")):
    """Calculate cost after roll-up, rounding each resulting component line."""
    quantities = roll_up(root, lines)
    multiplier = _waste_multiplier(waste_factor)
    total = Decimal("0")
    for code, quantity in quantities.items():
        total += _component_cost(code, quantity, parts, multiplier)
    return money_round(total)


def format_rp(value):
    """Format a Decimal as Indonesian Rupiah with two decimal places."""
    amount = money_round(value)
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    whole, fraction = f"{amount:.2f}".split(".")
    groups = []
    while whole:
        groups.append(whole[-3:])
        whole = whole[:-3]
    return "Rp " + sign + ".".join(reversed(groups)) + "," + fraction


def format_many(values):
    """Format a sequence of amounts in input order."""
    return tuple(format_rp(value) for value in values)
