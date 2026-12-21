import unittest
from unittest.mock import Mock, call

from dapr.ext.workflow._durabletask.task import CompletableTask

from relay import (
    PLAN, allocate_capacity, district_relay, load_roster, plan_district, seal_manifest,
)


class RelayTests(unittest.TestCase):
    def test_round_up_per_district(self):
        self.assertEqual([allocate_capacity(None, n) for n in (0, 1, 50, 51)], [0, 1, 1, 2])

    def test_child_activity_chain(self):
        ctx = Mock()
        row = PLAN["districts"][0]
        flow = plan_district(ctx, row)
        next(flow)
        flow.send(load_roster(None, row))
        flow.send(allocate_capacity(None, 120))
        with self.assertRaises(StopIteration) as done:
            flow.send(seal_manifest(None, row["district"]))
        self.assertEqual(ctx.call_activity.call_args_list, [
            call(load_roster, input=row),
            call(allocate_capacity, input=120),
            call(seal_manifest, input="north-ridge"),
        ])
        self.assertEqual(done.exception.value, {
            **row, "sleighLoads": 3, "manifestId": "MAN-north-ridge",
        })

    def test_reverse_completion_uses_child_results_in_input_order(self):
        ctx = Mock(instance_id="parent")
        tasks = [CompletableTask() for _ in PLAN["districts"]]
        ctx.call_child_workflow.side_effect = tasks
        flow = district_relay(ctx, PLAN)
        joined = next(flow)
        self.assertEqual(ctx.call_child_workflow.call_args_list, [
            call(plan_district, input=row, instance_id=f"parent-{i}")
            for i, row in enumerate(PLAN["districts"])
        ])
        # Deliberately differ from the input to catch totals computed by the parent.
        results = [
            {**row, "households": 50, "sleighLoads": 1, "manifestId": "MAN-" + row["district"]}
            for row in PLAN["districts"]
        ]
        for task, result in reversed(list(zip(tasks, results))):
            self.assertFalse(joined.is_complete)
            task.complete(result)
        with self.assertRaises(StopIteration) as done:
            flow.send(joined.get_result())
        self.assertEqual(done.exception.value, {
            "planId": "PLAN-24", "districts": results,
            "totalHouseholds": 150, "totalSleighLoads": 3,
        })

    def test_empty_plan(self):
        ctx = Mock()
        with self.assertRaises(StopIteration) as done:
            next(district_relay(ctx, {"planId": "empty", "districts": []}))
        ctx.call_child_workflow.assert_not_called()
        self.assertEqual(done.exception.value["totalSleighLoads"], 0)
