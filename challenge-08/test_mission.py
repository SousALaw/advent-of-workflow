import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

from mission import PLAN, WorkflowStatus, handle, launch, stage


class LaunchTests(unittest.TestCase):
    def simulate(self, decision):
        ctx = Mock()
        ctx.call_child_workflow.side_effect = lambda fn, input: fn(None, input)
        ctx.create_timer.side_effect = lambda duration: duration
        ctx.wait_for_external_event.side_effect = lambda key: key
        flow = launch(ctx, PLAN)
        event = next(flow)
        for i, name in enumerate(PLAN["stages"]):
            if i:
                self.assertEqual(event, timedelta(seconds=30))
                event = flow.send(None)
            self.assertEqual(event, {"stage": name, "status": "complete"})
            event = flow.send(event)
        self.assertEqual(event, "go-no-go")
        with self.assertRaises(StopIteration) as done:
            result = flow.send({"decision": decision})
            self.assertEqual(result, stage(None, "ignite"))
            flow.send(result)
        self.assertEqual(ctx.create_timer.call_count, 2)
        return done.exception.value

    def test_go(self):
        result = self.simulate("go")
        self.assertEqual(result["stagesCompleted"], 4)
        self.assertEqual(result["status"], "launched")
        self.assertEqual(result["stages"][-1]["stage"], "ignite")

    def test_no_go(self):
        result = self.simulate("no-go")
        self.assertEqual(result["stagesCompleted"], 3)
        self.assertEqual(result["status"], "scrubbed")

    def test_start_returns_a_poll_url(self):
        client = Mock()
        client.schedule_new_workflow.return_value = "mc-" + "a" * 32
        code, data = handle(client, "POST", "/launches", {})
        self.assertEqual(code, 202)
        self.assertEqual(data["statusUrl"], "/launches/" + data["instance"])
        client.wait_for_workflow_completion.assert_not_called()

    def test_running_launch_cannot_be_purged_or_rerun(self):
        client = Mock()
        client.get_workflow_state.return_value.runtime_status = WorkflowStatus.RUNNING
        path = "/launches/mc-" + "a" * 32
        self.assertEqual(handle(client, "DELETE", path, {})[0], 409)
        self.assertEqual(handle(client, "POST", path + "/rerun", {})[0], 409)
        self.assertEqual(handle(client, "POST", path + "/go-no-go", {})[0], 400)
        client.raise_workflow_event.assert_not_called()
        client.purge_workflow.assert_not_called()
        client.rerun_workflow_from_event.assert_not_called()

    def test_rerun_requires_a_restartable_event_id(self):
        client = Mock()
        client.get_workflow_state.return_value.runtime_status = WorkflowStatus.COMPLETED
        client.get_workflow_history.return_value = [
            SimpleNamespace(event_id=7, is_rerunnable=False),
            SimpleNamespace(event_id=8, is_rerunnable=True),
        ]
        path = "/launches/mc-" + "b" * 32 + "/rerun"
        for point in (0, 1, 7, None):
            self.assertEqual(handle(client, "POST", path, {"eventId": point})[0], 404)
        client.rerun_workflow_from_event.assert_not_called()
        self.assertEqual(handle(client, "POST", path, {"eventId": 8})[0], 202)
