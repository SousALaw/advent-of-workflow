import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from dapr.ext.workflow._durabletask.task import CompletableTask
import tubes


class BankTests(unittest.TestCase):
    @patch("tubes.DaprClient")
    def test_saves_before_failure_and_separates_instances(self, factory):
        state = {}
        client = factory.return_value.__enter__.return_value
        client.get_state.side_effect = lambda store, key: SimpleNamespace(data=state.get(key))
        client.save_state.side_effect = lambda store, key, value: state.update({key: value})
        tube = {"tubeId": "T1", "instance": "a", "failFirst": 1}
        with self.assertRaises(RuntimeError):
            tubes.test_tube(None, tube)
        self.assertEqual(tubes.test_tube(None, tube)["attempts"], 2)
        with self.assertRaises(RuntimeError):
            tubes.test_tube(None, {**tube, "instance": "b"})
        self.assertEqual(state, {"a-T1": "2", "b-T1": "1"})

    def test_fan_out_and_order(self):
        ctx = Mock(instance_id="run")
        tasks = [CompletableTask() for _ in tubes.BANK["tubes"]]
        ctx.call_activity.side_effect = [*tasks, CompletableTask()]
        flow = tubes.tube_bank(ctx, tubes.BANK)
        joined = next(flow)
        self.assertEqual(ctx.call_activity.call_count, 6)
        for call in ctx.call_activity.call_args_list:
            self.assertIs(call.args[0], tubes.test_tube)
            self.assertIsInstance(call.kwargs["retry_policy"], tubes.RetryPolicy)
        for task, tube in reversed(list(zip(tasks, tubes.BANK["tubes"]))):
            self.assertFalse(joined.is_complete)
            task.complete({"tubeId": tube["tubeId"], "attempts": tube["failFirst"] + 1})
        flow.send(joined.get_result())
        ctx.call_activity.assert_called_with(
            tubes.order_replacement, input={"supplier": "closed", "tubes": ["T1", "T3", "T5"]}
        )
        with self.assertRaises(StopIteration) as done:
            flow.send({"status": "ordered"})
        self.assertEqual(done.exception.value["totalAttempts"], 11)

    def test_closed_supplier(self):
        with self.assertRaisesRegex(tubes.NonRetryableError, "supplier closed"):
            tubes.order_replacement(None, {"supplier": "closed", "tubes": ["T1"]})

    def test_open_supplier(self):
        result = tubes.order_replacement(None, {"supplier": "open", "tubes": ["T3"]})
        self.assertEqual(result, {"status": "ordered", "tubes": ["T3"]})
