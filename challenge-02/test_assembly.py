import unittest
from unittest.mock import Mock

from dapr.ext.workflow._durabletask.task import CompletableTask

from assembly import CRATE, assembly, manufacture


class AssemblyTests(unittest.TestCase):
    def build(self, toys):
        pending = [CompletableTask() for _ in toys]
        ctx = Mock()
        ctx.call_activity.side_effect = pending
        workflow = assembly(ctx, {"crateId": "CR-7", "toys": toys})
        joined = next(workflow)
        self.assertEqual([c.kwargs["input"] for c in ctx.call_activity.call_args_list], toys)
        for task, code in reversed(list(zip(pending, toys))):
            self.assertFalse(joined.is_complete)
            task.complete(manufacture(None, code))
        self.assertTrue(joined.is_complete)
        with self.assertRaises(StopIteration) as done:
            workflow.send(joined.get_result())
        return done.exception.value

    def test_sample(self):
        self.assertEqual(self.build(CRATE["toys"]), {
            "crateId": "CR-7", "total": 6, "built": 5,
            "defective": ["YOYO"], "totalWeightGrams": 5000,
        })

    def test_duplicates_and_reverse_completion(self):
        result = self.build(["YOYO", "BLOCKS", "UNKNOWN", "BLOCKS", "PUZZLE"])
        self.assertEqual(result["defective"], ["YOYO", "UNKNOWN"])
        self.assertEqual(result["totalWeightGrams"], 1550)

    def test_all_defective(self):
        result = self.build(["YOYO", "YOYO"])
        self.assertEqual(result["built"], 0)
        self.assertEqual(result["totalWeightGrams"], 0)

    def test_empty(self):
        with self.assertRaises(StopIteration) as done:
            next(assembly(None, {"crateId": "empty", "toys": []}))
        self.assertEqual(done.exception.value["total"], 0)
