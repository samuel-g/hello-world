"""
EXERCISE 2 — COHESION: a gradebook
==================================

THE IDEA
    Cohesion is how well the things inside one unit belong together. A class
    with high cohesion has methods that all work on the same data for the same
    reason. A class with low cohesion is a filing cabinet someone stopped
    organising — a bag of loosely related functions that happen to share a
    namespace.

    The classic smell: a method that never touches `self`. If it doesn't use
    the object's data, why is it on the object? The last test in this file
    checks exactly that, by reading your source code.

    Cohesion and coupling are two views of the same decision. When you pull
    grade arithmetic out of the god class, you don't just make the class more
    focused — you make `letter_grade` testable with a bare number, no
    gradebook, no students, no setup. High cohesion tends to buy you low
    coupling for free.

HOW TO RUN
    python -m unittest exercise_2_cohesion -v
"""

import contextlib
import inspect
import io
import os
import unittest


# ---------------------------------------------------------------------------
# READ THIS FIRST — one class, four unrelated jobs. Do not edit.
# ---------------------------------------------------------------------------
class LegacyStudentTracker:
    def __init__(self, title):
        self.title = title
        self.scores = {}

    def add_score(self, student, score):
        if not isinstance(score, (int, float)):        # job 1: validation
            raise ValueError("score must be a number")
        if score < 0 or score > 100:
            raise ValueError("score must be between 0 and 100")
        self.scores.setdefault(student, []).append(score)

    def average_for(self, student):                    # job 2: arithmetic
        values = self.scores.get(student, [])
        return sum(values) / len(values) if values else 0.0

    def letter_for(self, student):                     # job 2, and note:
        avg = self.average_for(student)                # this needs a whole
        if avg >= 90: return "A"                       # gradebook object just
        if avg >= 80: return "B"                       # to grade one number
        if avg >= 70: return "C"
        if avg >= 60: return "D"
        return "F"

    def print_report(self):                            # job 3: presentation
        print(f"== {self.title} ==")
        for name in sorted(self.scores):
            print(f"{name}: {self.average_for(name):.1f} ({self.letter_for(name)})")

    def save_report(self, path):                       # job 4: persistence
        with open(path, "w") as f:
            f.write(f"== {self.title} ==\n")


# Ask yourself: which of these methods would change if the school switched
# from letter grades to a 4.0 scale? If it moved reports from stdout to a web
# page? If scores started arriving from an API instead of a form? Three
# different reasons to edit one class — three responsibilities that should
# have been three units.


# ---------------------------------------------------------------------------
# YOUR CODE HERE — split the four jobs apart
# ---------------------------------------------------------------------------
# TASK 2a. validate_score(score) -> None
#          A module-level function. Raises ValueError("score must be a number")
#          if score isn't an int/float, and ValueError("score must be between
#          0 and 100") if it's out of range. Returns None when valid.
#          Note: bool is a subclass of int in Python, so True would sneak past
#          a naive isinstance check. The tests care about this.
def validate_score(score) -> None:
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise ValueError("score must be a number")
    if score < 0 or score > 100:
        raise ValueError("score must be between 0 and 100")
# TASK 2b. average(scores) -> float
#          Module-level and pure. Mean of a list of numbers; 0.0 for empty.
#          It takes a LIST, not a student name and not a gradebook — that's
#          what makes it reusable anywhere numbers need averaging.
def average(scores) -> float:
    return sum(scores) / len(scores) if scores else 0.0
#
# TASK 2c. letter_grade(value) -> str
#          Module-level and pure. A >= 90, B >= 80, C >= 70, D >= 60, else F.
#          One rule, one function. Grading policy now lives in exactly one
#          place you can find.

def letter_grade(value) -> str:
    if value >= 90: return "A"
    if value >= 80: return "B"
    if value >= 70: return "C"
    if value >= 60: return "D"
    return "F"
#
# TASK 2d. Gradebook — holds the data and nothing else:
#            __init__(self)                      -> empty store, no title
#            add_score(self, student, score)     -> validate_score, then store
#            scores_for(self, student) -> list   -> [] for unknown students
#            students(self) -> list              -> names, sorted
#            as_dict(self) -> dict               -> {name: [scores]}, a COPY,
#                                                   so callers can't reach in
#                                                   and mutate your internals
class Gradebook:
    def __init__(self):
        self.scores = {}

    def add_score(self, student, score):
        validate_score(score)
        self.scores.setdefault(student, []).append(score)

    def scores_for(self, student) -> list:
        return self.scores.get(student, [])

    def students(self) -> list:
        return sorted(self.scores.keys())

    def as_dict(self) -> dict:
        return {name: list(scores) for name, scores in self.scores.items()}
#          Every method here touches the stored scores. That's cohesion.
#          Note what is NOT here: no averaging, no letters, no printing,
#          no saving. The tests assert those methods are gone.
#
# TASK 2e. ReportFormatter — presentation only:
#            __init__(self, title)
#            render(self, data) -> str
#
#          `data` is a plain dict of {name: [scores]} — NOT a Gradebook.
#          Taking the dumbest input that does the job is what keeps the
#          formatter usable with data from anywhere. It returns a string and
#          never prints; whoever calls it decides where the text goes.
#
#          Exact output — students sorted, averages to 1 decimal:
#              == Fall 2026 ==
#              Alice: 91.5 (A)
#              Bob: 72.0 (C)
#          Lines joined with "\n", no trailing newline. Empty data renders
#          just the header line.
class ReportFormatter:
    def __init__(self, title):
        self.title = title

    def render(self, data) -> str:
        lines = [f"== {self.title} =="]
        for name in sorted(data):
            avg = average(data[name])
            letter = letter_grade(avg)
            lines.append(f"{name}: {avg:.1f} ({letter})")
        return "\n".join(lines)

# ---------------------------------------------------------------------------
# TESTS — do not edit.
# ---------------------------------------------------------------------------
class TestValidation(unittest.TestCase):

    def test_accepts_valid_scores(self):
        for value in (0, 55, 88.5, 100):
            self.assertIsNone(validate_score(value))

    def test_rejects_out_of_range(self):
        for value in (-1, 101, 1000):
            with self.assertRaises(ValueError):
                validate_score(value)

    def test_rejects_non_numbers(self):
        for value in ("90", None, [90], True):
            with self.assertRaises(ValueError):
                validate_score(value)


class TestArithmetic(unittest.TestCase):
    """Notice: no Gradebook anywhere in this class. That's the payoff."""

    def test_average(self):
        self.assertAlmostEqual(average([90, 80, 100]), 90.0)
        self.assertAlmostEqual(average([50]), 50.0)

    def test_average_of_empty(self):
        self.assertAlmostEqual(average([]), 0.0)

    def test_letter_boundaries(self):
        cases = [(100, "A"), (90, "A"), (89.9, "B"), (80, "B"),
                 (79, "C"), (70, "C"), (69, "D"), (60, "D"), (59, "F"), (0, "F")]
        for value, expected in cases:
            self.assertEqual(letter_grade(value), expected, f"{value} -> {expected}")

    def test_grading_needs_no_object(self):
        """One number in, one letter out. No setup, no fixtures, no state."""
        self.assertEqual(letter_grade(85), "B")


class TestGradebook(unittest.TestCase):

    def setUp(self):
        self.book = Gradebook()
        self.book.add_score("Alice", 90)
        self.book.add_score("Alice", 93)
        self.book.add_score("Bob", 72)

    def test_stores_scores(self):
        self.assertEqual(self.book.scores_for("Alice"), [90, 93])
        self.assertEqual(self.book.scores_for("Bob"), [72])

    def test_unknown_student(self):
        self.assertEqual(self.book.scores_for("Nobody"), [])

    def test_students_sorted(self):
        self.assertEqual(self.book.students(), ["Alice", "Bob"])

    def test_validates_on_the_way_in(self):
        with self.assertRaises(ValueError):
            self.book.add_score("Alice", 150)
        self.assertEqual(self.book.scores_for("Alice"), [90, 93], "bad score stored")

    def test_as_dict_is_a_copy(self):
        data = self.book.as_dict()
        self.assertEqual(data["Bob"], [72])
        data["Bob"].append(999)
        data["Carol"] = [1]
        self.assertEqual(self.book.scores_for("Bob"), [72], "internals were mutated")
        self.assertEqual(self.book.students(), ["Alice", "Bob"])

    def test_other_responsibilities_are_gone(self):
        for gone in ("print_report", "save_report", "average_for", "letter_for"):
            self.assertFalse(hasattr(Gradebook, gone),
                             f"Gradebook still has {gone}() — that job moved out")


class TestReportFormatter(unittest.TestCase):

    def test_renders_from_a_plain_dict(self):
        """No Gradebook needed — the formatter works with any dict of scores."""
        text = ReportFormatter("Fall 2026").render({"Bob": [72], "Alice": [90, 93]})
        self.assertEqual(text, "== Fall 2026 ==\nAlice: 91.5 (A)\nBob: 72.0 (C)")

    def test_renders_empty(self):
        self.assertEqual(ReportFormatter("Fall 2026").render({}), "== Fall 2026 ==")

    def test_renders_from_a_gradebook_too(self):
        book = Gradebook()
        book.add_score("Alice", 90)
        book.add_score("Alice", 93)
        self.assertIn("Alice: 91.5 (A)", ReportFormatter("T").render(book.as_dict()))

    def test_returns_never_prints(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            ReportFormatter("T").render({"Alice": [90]})
        self.assertEqual(buffer.getvalue(), "", "render() printed instead of returning")

    def test_writes_no_files(self):
        before = set(os.listdir("."))
        ReportFormatter("T").render({"Alice": [90]})
        self.assertEqual(set(os.listdir(".")) - before, set())


class TestCohesionItself(unittest.TestCase):
    """These read your source code and check the SHAPE of your solution."""

    @staticmethod
    def _methods(cls):
        return [(name, fn) for name, fn in vars(cls).items()
                if inspect.isfunction(fn) and not name.startswith("__")]

    def test_every_gradebook_method_uses_self(self):
        """A method that ignores self is a free function hiding in a class."""
        for name, fn in self._methods(Gradebook):
            self.assertIn("self.", inspect.getsource(fn),
                          f"Gradebook.{name}() never touches self — it doesn't belong here")

    def test_every_formatter_method_uses_self(self):
        for name, fn in self._methods(ReportFormatter):
            self.assertIn("self.", inspect.getsource(fn),
                          f"ReportFormatter.{name}() never touches self")

    def test_pure_helpers_are_module_level(self):
        """average/letter_grade/validate_score depend on no object state,
        so they should not be attached to one."""
        for fn in (average, letter_grade, validate_score):
            self.assertTrue(inspect.isfunction(fn))
        for cls in (Gradebook, ReportFormatter):
            for name in ("average", "letter_grade", "validate_score"):
                self.assertFalse(hasattr(cls, name),
                                 f"{cls.__name__} absorbed {name}() — keep it free")


if __name__ == "__main__":
    unittest.main(verbosity=2)