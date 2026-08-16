"""
EXERCISE 1 — COUPLING: library late fees
========================================

THE IDEA
    Coupling is how much one piece of code depends on the details of another.
    You don't measure it by reading the code — you measure it by trying to
    TEST the code. Tightly coupled code drags the whole world into every test:
    the real clock, the real filesystem, real global state.

    So this exercise is rigged. The tests below inject a fake clock, a fake
    notifier, and an explicit config. The legacy function CANNOT pass them —
    not because it's buggy, but because it gives you nowhere to plug in.
    That "nowhere to plug in" feeling is what coupling actually is.

HOW TO RUN
    python -m unittest exercise_1_coupling -v

    12 failing tests. Work through the TASK comments in order.
"""

from dataclasses import dataclass
from datetime import date, datetime
import contextlib
import io
import os
import unittest


# ---------------------------------------------------------------------------
# READ THIS FIRST — the coupled version. Do not edit, do not run.
# ---------------------------------------------------------------------------
FEE_PER_DAY = 0.25          # global config, baked in
MAX_FEE = 10.00             # global config, baked in
SENT_NOTICES = []           # global mutable state, shared by every caller


def legacy_process_overdue(title, due_date_str):
    due = datetime.strptime(due_date_str, "%Y-%m-%d")
    days_late = (datetime.now() - due).days              # (1) hidden clock
    fee = min(days_late * FEE_PER_DAY, MAX_FEE)          # (2) global config
    with open("notices.log", "a") as f:                  # (3) real filesystem
        f.write(f"{title}: ${fee:.2f}\n")
    SENT_NOTICES.append(title)                           # (4) global state
    print(f"Notice: {title} is {days_late} days late.")  # (5) I/O inside logic
    return fee


# Before writing any code, answer these for yourself:
#   - How would you test the $10 cap? (You'd have to wait 40 days.)
#   - How would you run two tests in a row? (SENT_NOTICES remembers the first.)
#   - How would you check the message text? (You'd have to capture stdout.)
#   - How would you run this on a machine with a read-only disk? (You couldn't.)
# Five dependencies, none of them visible in the function signature. That is
# the tell: a signature that lies about what the function needs.


# ---------------------------------------------------------------------------
# YOUR CODE HERE
# ---------------------------------------------------------------------------
# The fix is one move applied five times: make each hidden dependency an
# explicit parameter. Config becomes an argument. "Now" becomes an argument.
# The thing that sends becomes an argument.
#
# TASK 1a. FeePolicy — a frozen dataclass holding the config that used to be
#          global:  per_day: float = 0.25   and   max_fee: float = 10.00
@dataclass(frozen=True)
class FeePolicy:
    per_day: float = 0.25
    max_fee: float = 10.00

#
# TASK 1b. LateFee — a frozen dataclass holding a RESULT, so the calculation
#          can hand back data instead of printing it:
#            title: str, days_late: int, amount: float
@dataclass(frozen=True)
class LateFee:
    title: str
    days_late: int
    amount: float

#
# TASK 1c. calculate_late_fee(title, due, today, policy) -> LateFee
#          A pure function: same inputs always give the same output, touches
#          nothing outside itself. `due` and `today` are datetime.date objects
#          — passing `today` in is what kills the hidden clock dependency.
#            days_late = days between the dates, but never below 0
#            amount    = days_late * policy.per_day, capped at policy.max_fee

def calculate_late_fee(title, due, today, policy) -> LateFee:
    days_late = max(0, (today - due).days)
    amount = min(days_late * policy.per_day, policy.max_fee)
    return LateFee(title=title, days_late=days_late, amount=amount)

#
# TASK 1d. format_notice(fee: LateFee) -> str
#          Returns the message. Does NOT print it. Exact format:
#            'Dune' is 10 days late. Fee: $2.50
#          (single quotes around the title, amount to 2 decimals)
def format_notice(fee: LateFee) -> str:
    return f"'{fee.title}' is {fee.days_late} days late. Fee: ${fee.amount:.2f}"
#
# TASK 1e. OverdueService — the only piece allowed to touch the outside world,
#          and even then only through things handed to it:
#            __init__(self, policy, notifier)  -> store both on self
#            process(self, title, due, today) -> LateFee
#                calculate the fee, format the message,
#                call self.notifier.send(message), return the LateFee
class OverdueService:
    def __init__(self, policy: FeePolicy, notifier):
        self.policy = policy
        self.notifier = notifier

    def process(self, title: str, due: date, today: date) -> LateFee:
        fee = calculate_late_fee(title, due, today, self.policy)
        message = format_notice(fee)
        self.notifier.send(message)
        return fee
#
#          `notifier` is any object with a .send(message) method. You never
#          import it, never construct it, never name its class. In production
#          it emails; in the tests below it appends to a list. Neither one
#          knows about the other — that's the payoff.


# ---------------------------------------------------------------------------
# TESTS — do not edit.
# ---------------------------------------------------------------------------
class FakeNotifier:
    """A stand-in for the real emailer. It exists only because the code under
    test asks for *something with .send()*, not for a specific class."""

    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


DUE = date(2026, 1, 1)


class TestPureCalculation(unittest.TestCase):

    def test_basic_fee(self):
        fee = calculate_late_fee("Dune", DUE, date(2026, 1, 11), FeePolicy())
        self.assertEqual(fee.days_late, 10)
        self.assertAlmostEqual(fee.amount, 2.50)
        self.assertEqual(fee.title, "Dune")

    def test_cap_applies(self):
        """Testable in microseconds. Under the legacy code you'd wait 40 days."""
        fee = calculate_late_fee("Dune", DUE, date(2026, 4, 1), FeePolicy())
        self.assertAlmostEqual(fee.amount, 10.00)

    def test_not_late_is_never_negative(self):
        fee = calculate_late_fee("Dune", DUE, date(2025, 12, 20), FeePolicy())
        self.assertEqual(fee.days_late, 0)
        self.assertAlmostEqual(fee.amount, 0.0)

    def test_policy_is_injected_not_global(self):
        """Change the config per call — no global to reach for and mutate."""
        strict = FeePolicy(per_day=1.00, max_fee=100.00)
        fee = calculate_late_fee("Dune", DUE, date(2026, 1, 11), strict)
        self.assertAlmostEqual(fee.amount, 10.00)

    def test_is_pure(self):
        """Same inputs, same answer, forever. No clock, no state, no surprises."""
        args = ("Dune", DUE, date(2026, 1, 11), FeePolicy())
        self.assertEqual(calculate_late_fee(*args), calculate_late_fee(*args))

    def test_calculation_is_silent(self):
        """Logic that prints cannot be composed. Logic that returns can."""
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            calculate_late_fee("Dune", DUE, date(2026, 1, 11), FeePolicy())
        self.assertEqual(buffer.getvalue(), "", "calculation printed something")


class TestFormatting(unittest.TestCase):

    def test_exact_message(self):
        fee = LateFee(title="Dune", days_late=10, amount=2.5)
        self.assertEqual(format_notice(fee), "'Dune' is 10 days late. Fee: $2.50")

    def test_formatting_is_silent(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            format_notice(LateFee("Dune", 10, 2.5))
        self.assertEqual(buffer.getvalue(), "", "format_notice printed something")


class TestService(unittest.TestCase):

    def test_sends_through_the_injected_notifier(self):
        notifier = FakeNotifier()
        service = OverdueService(FeePolicy(), notifier)
        fee = service.process("Dune", DUE, date(2026, 1, 11))
        self.assertEqual(notifier.sent, ["'Dune' is 10 days late. Fee: $2.50"])
        self.assertAlmostEqual(fee.amount, 2.50)

    def test_two_services_do_not_share_state(self):
        """The legacy SENT_NOTICES list made this impossible."""
        a, b = FakeNotifier(), FakeNotifier()
        OverdueService(FeePolicy(), a).process("Dune", DUE, date(2026, 1, 11))
        OverdueService(FeePolicy(), b).process("Ubik", DUE, date(2026, 1, 6))
        self.assertEqual(len(a.sent), 1)
        self.assertEqual(len(b.sent), 1)
        self.assertIn("Ubik", b.sent[0])

    def test_policy_flows_through_the_service(self):
        notifier = FakeNotifier()
        service = OverdueService(FeePolicy(per_day=2.00, max_fee=100.00), notifier)
        self.assertAlmostEqual(
            service.process("Dune", DUE, date(2026, 1, 11)).amount, 20.00
        )

    def test_touches_no_files(self):
        """Nothing writes to disk, so the test suite leaves no mess behind."""
        before = set(os.listdir("."))
        OverdueService(FeePolicy(), FakeNotifier()).process(
            "Dune", DUE, date(2026, 1, 11)
        )
        self.assertEqual(set(os.listdir(".")) - before, set())


if __name__ == "__main__":
    unittest.main(verbosity=2)