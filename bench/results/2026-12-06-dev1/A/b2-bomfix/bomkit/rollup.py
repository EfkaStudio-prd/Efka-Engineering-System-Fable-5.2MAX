"""Expansion of a multi-level bill of materials."""
from collections import defaultdict
from decimal import Decimal
from .model import BomLine, as_decimal, clean_code


class BomCycleError(ValueError):
    """Raised when expansion reaches an ancestor again."""
    def __init__(self, path):
        self.path = tuple(path)
        super().__init__("BOM cycle: " + " -> ".join(self.path))

    def __str__(self):
        return "BOM cycle: " + " -> ".join(self.path)


def _children(lines):
    result = defaultdict(list)
    for line in lines:
        if not isinstance(line, BomLine):
            raise TypeError("lines must contain BomLine objects")
        result[line.parent].append(line)
    return result


def _normalise_lines(lines):
    """Materialise an iterable once, allowing generators as well as lists."""
    return list(lines)


def _leaf_codes(root, lines):
    """Return sorted leaves, primarily useful for presenting a BOM report."""
    children = _children(_normalise_lines(lines))
    found = set()
    todo = [clean_code(root)]
    while todo:
        code = todo.pop()
        if code not in children:
            found.add(code)
        else:
            todo.extend(line.child for line in children[code])
    return tuple(sorted(found))


def roll_up(root, lines, quantity=Decimal("1")):
    """Return leaf-code to required quantity, expanding every edge."""
    children = _children(_normalise_lines(lines))
    totals = defaultdict(Decimal)
    active = []
    def visit(code, multiplier):
        if code in active:
            start = active.index(code)
            raise BomCycleError(active[start:] + [code])
        if code not in children:
            totals[code] += multiplier
            return
        active.append(code)
        for line in children[code]:
            visit(line.child, multiplier * line.quantity)
        active.pop()
    visit(clean_code(root), as_decimal(quantity))
    return dict(totals)


def flatten(root, lines, quantity=Decimal("1")):
    """Alias-style report helper returning sorted (code, quantity) pairs."""
    values = roll_up(root, lines, quantity)
    return tuple(sorted(values.items()))
