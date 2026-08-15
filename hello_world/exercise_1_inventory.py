"""
EXERCISE 1 — From a hand-written class to a dataclass
=====================================================

GOAL
    Understand what @dataclass actually generates for you:
    __init__, __repr__, __eq__, default values, and default_factory.

HOW TO RUN
    In the VS Code terminal:   python -m unittest exercise_1_inventory.py -v
    Or open the Testing panel (flask icon) and click Run.

    All tests fail right now. Make them pass by editing ONLY the
    "YOUR CODE HERE" section. Run the tests after every small change.

WHY THIS MATTERS
    Read `LegacyItem` below first. Count the lines of boilerplate.
    Your job is to produce the same behaviour with ~6 lines.
"""

from dataclasses import dataclass, field
import unittest


# ---------------------------------------------------------------------------
# READ THIS FIRST — the old way. Do not edit.
# ---------------------------------------------------------------------------
class LegacyItem:
    def __init__(self, name, price, quantity=0, tags=None):
        self.name = name
        self.price = price
        self.quantity = quantity
        self.tags = tags if tags is not None else []

    def __repr__(self):
        return (f"LegacyItem(name={self.name!r}, price={self.price!r}, "
                f"quantity={self.quantity!r}, tags={self.tags!r})")

    def __eq__(self, other):
        if not isinstance(other, LegacyItem):
            return NotImplemented
        return (self.name, self.price, self.quantity, self.tags) == \
               (other.name, other.price, other.quantity, other.tags)


# ---------------------------------------------------------------------------
# YOUR CODE HERE
# ---------------------------------------------------------------------------
# TASK 1a. Turn Item into a dataclass with the same four fields as LegacyItem:
#            name: str
#            price: float
#            quantity: int   -> defaults to 0
#            tags: list[str] -> defaults to an EMPTY LIST
#
#          Gotcha to discover: writing `tags: list[str] = []` raises a
#          ValueError the moment Python imports this file. Try it once, read
#          the error, then fix it with field(default_factory=list).
#          Ask yourself: why does a dataclass forbid a mutable default when
#          LegacyItem's `tags=None` trick was allowed?
#
# TASK 1b. Add a method `total_value()` that returns price * quantity.
#          Methods work in a dataclass exactly like any normal class.
#
# TASK 1c. Add a method `restock(self, amount)` that increases quantity.
#          (This proves dataclasses are mutable by default.)

@dataclass
class Item:
    name: str
    price: float
    quantity: int = 0
    tags: list[str] = field(default_factory=list)

    def total_value(self) -> float:
        return self.price * self.quantity

    def restock(self, amount: int) -> None:
        self.quantity += amount
# ---------------------------------------------------------------------------
# TESTS — do not edit. These describe the behaviour you must produce.
# ---------------------------------------------------------------------------
class TestItem(unittest.TestCase):

    def test_init_is_generated(self):
        """@dataclass writes __init__ from the annotated fields."""
        item = Item("Widget", 9.99, 5, ["hardware"])
        self.assertEqual(item.name, "Widget")
        self.assertEqual(item.price, 9.99)
        self.assertEqual(item.quantity, 5)
        self.assertEqual(item.tags, ["hardware"])

    def test_defaults(self):
        """quantity defaults to 0 and tags defaults to an empty list."""
        item = Item("Widget", 9.99)
        self.assertEqual(item.quantity, 0)
        self.assertEqual(item.tags, [])

    def test_each_instance_gets_its_own_list(self):
        """The whole point of default_factory: no shared mutable state."""
        a = Item("A", 1.0)
        b = Item("B", 2.0)
        a.tags.append("sale")
        self.assertEqual(b.tags, [], "b.tags changed when a.tags did!")

    def test_repr_is_generated(self):
        """__repr__ comes free and shows every field."""
        item = Item("Widget", 9.99, 5)
        text = repr(item)
        self.assertIn("Item(", text)
        self.assertIn("name='Widget'", text)
        self.assertIn("quantity=5", text)

    def test_eq_compares_values_not_identity(self):
        """__eq__ comes free: two separate objects with equal fields are ==."""
        self.assertEqual(Item("Widget", 9.99, 5), Item("Widget", 9.99, 5))
        self.assertNotEqual(Item("Widget", 9.99, 5), Item("Widget", 9.99, 6))

    def test_total_value(self):
        self.assertAlmostEqual(Item("Widget", 2.50, 4).total_value(), 10.0)

    def test_restock_mutates(self):
        item = Item("Widget", 1.0, quantity=2)
        item.restock(3)
        self.assertEqual(item.quantity, 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)