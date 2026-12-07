"""Small immutable data model for BOM records.

The model deliberately contains no I/O. Decimal values are retained so callers
can perform exact calculations from CSV data through reporting.
"""
from dataclasses import dataclass
from decimal import Decimal


def as_decimal(value):
    """Convert a public numeric value without introducing a binary float."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def clean_code(value):
    """Return a code in the canonical representation used by the graph."""
    code = str(value).strip()
    if not code:
        raise ValueError("part code cannot be empty")
    return code


@dataclass(frozen=True)
class Part:
    """A catalogue part and its price in the reporting currency."""
    code: str
    name: str = ""
    unit_cost: Decimal = Decimal("0")

    def __post_init__(self):
        object.__setattr__(self, "code", clean_code(self.code))
        object.__setattr__(self, "name", str(self.name).strip())
        object.__setattr__(self, "unit_cost", as_decimal(self.unit_cost))
        if self.unit_cost < 0:
            raise ValueError("unit cost cannot be negative")

    def display_name(self):
        """Use the friendly name where available, otherwise the code."""
        return self.name or self.code

    def priced(self):
        """Whether this catalogue entry has a non-zero price."""
        return self.unit_cost != Decimal("0")


@dataclass(frozen=True)
class BomLine:
    """One parent-to-child edge in a bill of materials."""
    parent: str
    child: str
    quantity: Decimal
    unit: str = "mm"

    def __post_init__(self):
        object.__setattr__(self, "parent", clean_code(self.parent))
        object.__setattr__(self, "child", clean_code(self.child))
        object.__setattr__(self, "quantity", as_decimal(self.quantity))
        object.__setattr__(self, "unit", str(self.unit).lower().strip())
        if self.quantity <= 0:
            raise ValueError("BOM quantity must be positive")

    def scaled(self, factor):
        """Return a line with its quantity multiplied by a Decimal factor."""
        return BomLine(self.parent, self.child, self.quantity * as_decimal(factor), self.unit)

    def key(self):
        """Stable edge key useful to callers grouping duplicate CSV rows."""
        return self.parent, self.child, self.unit
