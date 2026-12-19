import unittest
from datetime import timedelta
from unittest.mock import Mock

from dapr.ext.workflow._durabletask.task import CompletableTask

from terminal import CHILD, score_conduct, terminal


class TerminalTests(unittest.TestCase):
    def simulate(self, score, operator=None):
        ctx = Mock()
        event, timer = CompletableTask(), CompletableTask()
        ctx.wait_for_external_event.return_value = event
        ctx.create_timer.return_value = timer
        workflow = terminal(ctx, CHILD)
        next(workflow)
        ctx.call_activity.assert_called_once_with(score_conduct, input=CHILD["deeds"])
        with self.assertRaises(StopIteration) as done:
            race = workflow.send(score)
            self.assertFalse(race.is_complete)
            if operator:
                event.complete({"verdict": operator})
            else:
                timer.complete(None)
            workflow.send(race.get_result())
        if 40 <= score <= 60:
            ctx.wait_for_external_event.assert_called_once_with("verdict")
            ctx.create_timer.assert_called_once_with(timedelta(seconds=15))
            self.assertEqual(done.exception.value["band"], "grey")
        else:
            ctx.wait_for_external_event.assert_not_called()
            ctx.create_timer.assert_not_called()
        result = done.exception.value
        self.assertEqual(result["score"], score)
        return result["decider"], result["verdict"], result["giftBudget"]

    def test_sample(self):
        score = score_conduct(None, CHILD["deeds"])
        self.assertEqual(score, 50)
        self.assertEqual(self.simulate(score, "naughty"), ("operator", "naughty", 0))
        self.assertEqual(self.simulate(score), ("timeout", "nice", 100))

    def test_inclusive_boundaries(self):
        self.assertEqual(self.simulate(40, "nice"), ("operator", "nice", 100))
        self.assertEqual(self.simulate(60, "naughty"), ("operator", "naughty", 0))

    def test_outside_grey_band_skips_both_waits(self):
        self.assertEqual(self.simulate(39), ("score", "naughty", 0))
        self.assertEqual(self.simulate(61), ("score", "nice", 100))

    def test_empty_deeds(self):
        self.assertEqual(score_conduct(None, []), 0)
