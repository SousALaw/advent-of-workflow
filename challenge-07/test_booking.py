import unittest
from unittest.mock import Mock

import booking as b


class BookingTests(unittest.TestCase):
    def exercise(self, failure=None):
        ctx = Mock()
        ctx.call_activity.side_effect = lambda fn, **opts: (fn, opts)
        order = {**b.BOOKING, "pilotAvailable": failure != "assign_pilot"}
        flow = b.book_sleigh(ctx, order)
        job = next(flow)
        while True:
            fn, opts = job
            if not fn.__name__.startswith("release"):
                self.assertIsInstance(opts["retry_policy"], b.RetryPolicy)
            try:
                if fn.__name__ == failure:
                    job = flow.throw(b.TaskFailedError("exhausted", Mock()))
                else:
                    job = flow.send(fn(None, opts["input"]))
            except StopIteration as done:
                return done.value

    def test_no_pilot(self):
        with self.assertRaisesRegex(RuntimeError, "pilot unavailable"):
            b.assign_pilot(None, b.BOOKING)
        result = self.exercise("assign_pilot")
        self.assertEqual(result["status"], "compensated")
        self.assertEqual(result["failedStep"], "assign_pilot")
        self.assertEqual(result["completedSteps"], [
            "reserve_stock", "reserve_wrapping_line", "reserve_sleigh_bay"
        ])
        self.assertEqual(result["compensations"], [
            "release_sleigh_bay", "release_wrapping_line", "release_stock"
        ])
        self.assertEqual(result["compensationsRun"], 3)

    def test_midway_failure(self):
        result = self.exercise("reserve_sleigh_bay")
        self.assertEqual(result["compensations"], ["release_wrapping_line", "release_stock"])

    def test_no_completed_reservations(self):
        self.assertEqual(self.exercise("reserve_stock")["compensations"], [])

    def test_success(self):
        result = self.exercise()
        self.assertEqual(result["status"], "booked")
        self.assertIsNone(result["failedStep"])
        self.assertEqual(result["compensationsRun"], 0)
