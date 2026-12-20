import unittest
from datetime import timedelta
from unittest.mock import Mock

from monitor import INITIAL, monitor, read_telemetry


class MonitorTests(unittest.TestCase):
    def generation(self, state, reading=None):
        ctx = Mock()
        workflow = monitor(ctx, state)
        self.assertIs(next(workflow), ctx.call_activity.return_value)
        request = {"reindeer": state["reindeer"], "cycle": state["cycle"]}
        ctx.call_activity.assert_called_once_with(read_telemetry, input=request)
        if reading is None:
            reading = read_telemetry(None, request)
        try:
            timer = workflow.send(reading)
        except StopIteration as done:
            ctx.create_timer.assert_not_called()
            ctx.continue_as_new.assert_not_called()
            return done.value
        self.assertIs(timer, ctx.create_timer.return_value)
        ctx.create_timer.assert_called_once_with(timedelta(seconds=3))
        ctx.continue_as_new.assert_not_called()
        with self.assertRaises(StopIteration):
            workflow.send(None)
        ctx.continue_as_new.assert_called_once()
        return ctx.continue_as_new.call_args.args[0]

    def test_alerts_survive_restarts(self):
        state = INITIAL
        for cycle in (2, 3, 4):
            state = self.generation(state)
            self.assertEqual(state["cycle"], cycle)
        self.assertEqual(self.generation(state), {
            "reindeer": "Comet", "cyclesRun": 4, "status": "flight-ready",
            "alertCount": 2, "alerts": [
                {"cycle": 2, "metric": "heartRate", "value": 91},
                {"cycle": 3, "metric": "harnessTension", "value": 455},
            ],
        })
        self.assertEqual(INITIAL["alerts"], [])

    def test_budget_includes_last_reading(self):
        state = self.generation({**INITIAL, "cycleBudget": 2})
        result = self.generation(state)
        self.assertEqual(result["status"], "budget-exhausted")
        self.assertEqual(result["cyclesRun"], 2)
        self.assertEqual(result["alertCount"], 1)

    def test_ready_wins_on_last_cycle(self):
        result = self.generation({**INITIAL, "cycle": 4, "cycleBudget": 4})
        self.assertEqual(result["status"], "flight-ready")

    def test_strict_thresholds_and_simultaneous_alerts(self):
        reading = {"heartRate": 85, "harnessTension": 400, "flightReady": True}
        self.assertEqual(self.generation(INITIAL, reading)["alertCount"], 0)
        reading.update(heartRate=86, harnessTension=401)
        self.assertEqual(self.generation(INITIAL, reading)["alertCount"], 2)
